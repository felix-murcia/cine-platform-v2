"""Adaptador de salida PostgreSQL - Repositorio de series"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.orm import Session, selectinload

from src.catalog.adapters.persistence.serie_model import EpisodeModel, SerieModel
from src.catalog.domain.models import CatalogEntryRef, Episode, PosterImage, Serie
from src.catalog.domain.ports.out.repositories import (
    ISerieRepository,
)
from src.shared.kernel.media_references import IMediaReferencePurger
from src.shared.kernel.media_type import MediaType
from src.shared.persistence.busqueda import contiene
from src.shared.persistence.repository_base import PostgresRepository, id_value


def _episode_model_to_domain(model: EpisodeModel) -> Episode:
    return Episode(
        id=UUID(model.id) if model.id else None,
        serie_id=UUID(model.serie_id) if model.serie_id else None,
        season=model.season,
        episode_number=model.episode_number,
        title=model.title,
        path=model.path,
        filename=model.filename,
        thumbnail=model.thumbnail,
        duration=model.duration,
        size=model.size,
        imdb_id=model.imdb_id,
        plot=model.plot,
        aired_date=model.aired_date,
        codec=model.codec,
        resolution=model.resolution,
        is_optimized=model.is_optimized,
    )


_EPISODE_FIELDS = (
    "season",
    "episode_number",
    "title",
    "path",
    "filename",
    "thumbnail",
    "duration",
    "size",
    "imdb_id",
    "plot",
    "aired_date",
    "codec",
    "resolution",
    "is_optimized",
)


def _match_episodes(
    existing: list[EpisodeModel], incoming: list[Episode]
) -> list[tuple[EpisodeModel | None, Episode]]:
    """Empareja por fichero y, si cambió, por temporada y número."""
    libres = list(existing)
    parejas: dict[int, EpisodeModel] = {}
    for clave in (
        lambda e: e.filename,
        lambda e: (e.season, e.episode_number),
    ):
        for i, episode in enumerate(incoming):
            if i in parejas:
                continue
            model = next((m for m in libres if clave(m) == clave(episode)), None)
            if model is not None:
                libres.remove(model)
                parejas[i] = model
    return [(parejas.get(i), episode) for i, episode in enumerate(incoming)]


def _serie_model_to_domain(model: SerieModel) -> Serie:
    episodes = [_episode_model_to_domain(e) for e in (model.episodes or [])]
    return Serie(
        id=UUID(model.id) if model.id else None,
        name=model.name,
        year_start=model.year_start,
        year_end=model.year_end,
        path=model.path or "",
        thumbnail=model.thumbnail,
        imdb_id=model.imdb_id,
        plot=model.plot,
        genre=model.genre,
        creator=model.creator,
        actors=model.actors,
        poster=model.poster,
        has_poster=model.poster_mime is not None,
        imdb_rating=model.imdb_rating,
        total_seasons=model.total_seasons,
        trailer_url=model.trailer_url,
        metadata_source=model.metadata_source,
        created_at=model.created_at,
        episodes=episodes,
    )


def _serie_domain_to_model(serie: Serie) -> SerieModel:
    model = SerieModel()
    serie_id = id_value(serie.id)
    if serie_id:
        model.id = serie_id
    model.name = serie.name
    model.year_start = serie.year_start
    model.year_end = serie.year_end
    model.path = serie.path or None
    model.thumbnail = serie.thumbnail
    model.imdb_id = serie.imdb_id
    model.plot = serie.plot
    model.genre = serie.genre
    model.creator = serie.creator
    model.actors = serie.actors
    model.poster = serie.poster
    model.imdb_rating = serie.imdb_rating
    model.total_seasons = serie.total_seasons
    model.trailer_url = serie.trailer_url
    model.metadata_source = serie.metadata_source
    return model


class PostgresSerieRepository(PostgresRepository, ISerieRepository):
    """Implementación PostgreSQL de ISerieReader e ISerieWriter."""

    def __init__(
        self,
        session: Session,
        auto_commit: bool = False,
        purgers: Sequence[IMediaReferencePurger] | None = None,
    ):
        super().__init__(session, auto_commit=auto_commit)
        self._purgers = purgers

    def save(self, serie: Serie) -> Serie:
        model = _serie_domain_to_model(serie)
        self._session.add(model)
        self._session.flush()

        self._sync_episodes(model, serie.episodes)
        self._persist()

        return _serie_model_to_domain(model)

    def update(self, serie: Serie) -> Serie:
        if not serie.id:
            raise ValueError("serie.id es requerido para actualizar")
        model = self._session.get(SerieModel, str(serie.id))
        if model is None:
            raise ValueError(f"Serie {serie.id} no existe")
        model.name = serie.name
        model.year_start = serie.year_start
        model.year_end = serie.year_end
        model.path = serie.path or None
        model.thumbnail = serie.thumbnail
        model.imdb_id = serie.imdb_id
        model.plot = serie.plot
        model.genre = serie.genre
        model.creator = serie.creator
        model.actors = serie.actors
        if model.poster != serie.poster:
            model.poster_image = model.poster_mime = None
        model.poster = serie.poster
        model.imdb_rating = serie.imdb_rating
        model.total_seasons = serie.total_seasons
        model.trailer_url = serie.trailer_url
        model.metadata_source = serie.metadata_source
        self._sync_episodes(model, serie.episodes)
        self._persist()
        return _serie_model_to_domain(model)

    def save_poster(self, serie_id: str, poster: PosterImage) -> None:
        model = self._session.get(SerieModel, serie_id)
        if model is None:
            raise ValueError(f"Serie {serie_id} no existe")
        model.poster_image, model.poster_mime = poster.content, poster.mime
        self._persist()

    def get_poster_version(self, serie_id: str) -> str | None:
        updated_at = (
            self._session.query(SerieModel.updated_at)
            .filter(SerieModel.id == serie_id)
            .scalar()
        )
        return updated_at.isoformat() if updated_at else None

    def get_poster(self, serie_id: str) -> PosterImage | None:
        row = (
            self._session.query(SerieModel.poster_image, SerieModel.poster_mime)
            .filter(SerieModel.id == serie_id)
            .first()
        )
        if row is None or not row[0]:
            return None
        return PosterImage(bytes(row[0]), row[1] or "image/avif")

    def _sync_episodes(self, model: SerieModel, episodes: list[Episode]) -> None:
        """Conserva el id de cada episodio: progreso y favoritos apuntan a él."""
        parejas = _match_episodes(list(model.episodes), episodes)
        conservados = [m for m, _ in parejas if m is not None]
        sobrantes = [m for m in model.episodes if m not in conservados]
        if sobrantes:
            self._purge([(MediaType.EPISODE, str(m.id)) for m in sobrantes])
        for sobrante in sobrantes:
            model.episodes.remove(sobrante)
        # Borrar antes de insertar: el nombre de fichero es único.
        self._session.flush()
        for ep_model, episode in parejas:
            if ep_model is None:
                ep_model = EpisodeModel()
                model.episodes.append(ep_model)
            for field in _EPISODE_FIELDS:
                setattr(ep_model, field, getattr(episode, field))
        self._session.flush()

    def _purge(self, referencias: list[tuple[MediaType, str]]) -> None:
        if self._purgers is None:
            raise RuntimeError("Borrar series o episodios exige los purgadores")
        for purger in self._purgers:
            for media_type, media_id in referencias:
                purger.purge(media_type, media_id)

    def delete(self, serie_id: str) -> bool:
        model = self._session.get(SerieModel, serie_id)
        if model is None:
            return False
        referencias = [(MediaType.SERIE, serie_id)]
        referencias += [(MediaType.EPISODE, str(e.id)) for e in model.episodes]
        self._purge(referencias)
        self._session.delete(model)
        self._persist()
        return True

    def get_by_id(self, serie_id: str) -> Serie | None:
        model = self._session.get(SerieModel, serie_id)
        return _serie_model_to_domain(model) if model else None

    def get_with_episodes(self, serie_id: str) -> Serie | None:
        model = (
            self._session.query(SerieModel).filter(SerieModel.id == serie_id).first()
        )
        return _serie_model_to_domain(model) if model else None

    def _listing(self):
        """Consulta de listados: los episodios se cargan en una sola consulta."""
        return self._session.query(SerieModel).options(
            selectinload(SerieModel.episodes)
        )

    @staticmethod
    def _by_name(query):
        """Orden total: sin él, LIMIT/OFFSET repite u omite filas."""
        return query.order_by(SerieModel.name, SerieModel.id)

    def list_paginated(self, limit: int, offset: int) -> tuple[list[Serie], int]:
        query = self._listing()
        total = query.count()
        models = self._by_name(query).offset(offset).limit(limit).all()
        return [_serie_model_to_domain(m) for m in models], total

    def list_all(self) -> list[Serie]:
        models = self._listing().all()
        return [_serie_model_to_domain(m) for m in models]

    def get_by_genre(self, genre: str) -> list[Serie]:
        models = self._listing().filter(SerieModel.genre == genre).all()
        return [_serie_model_to_domain(m) for m in models]

    def find_by_name(self, name: str) -> Serie | None:
        model = self._listing().filter(SerieModel.name == name).first()
        return _serie_model_to_domain(model) if model else None

    def list_by_metadata_source(self, source: str) -> list[Serie]:
        models = self._listing().filter(SerieModel.metadata_source == source).all()
        return [_serie_model_to_domain(m) for m in models]

    def list_file_refs(self) -> list[CatalogEntryRef]:
        rows = self._session.query(SerieModel.id, SerieModel.name, SerieModel.path)
        return [CatalogEntryRef(str(i), name, path or "") for i, name, path in rows]

    def search_paginated(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Serie], int]:
        q = self._listing().filter(contiene(SerieModel.name, query))
        total = q.count()
        models = self._by_name(q).offset(offset).limit(limit).all()
        return [_serie_model_to_domain(m) for m in models], total

    def get_episode_by_id(self, episode_id: str) -> Episode | None:
        model = self._session.get(EpisodeModel, episode_id)
        return _episode_model_to_domain(model) if model else None

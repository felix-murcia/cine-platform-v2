"""Adaptador de salida PostgreSQL - Repositorio de películas"""

import base64
import binascii
import logging

from sqlalchemy import func
from sqlalchemy.orm import defer

from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.domain.filters import MovieFilter
from src.catalog.domain.models import CatalogEntryRef, Movie, PosterImage
from src.catalog.domain.ports.out.repositories import (
    IMoviePosterReader,
    IMovieReader,
    IMovieWriter,
)
from src.comments.adapters.persistence.comment_model import CommentModel
from src.player.adapters.persistence.progress_model import ProgressModel
from src.shared.kernel.media_type import MediaType
from src.shared.persistence.repository_base import PostgresRepository, id_value
from src.watchlist.adapters.persistence.watchlist_models import (
    FavoriteModel,
    WatchHistoryModel,
    WatchlistItemModel,
)

logger = logging.getLogger(__name__)


def _poster_data_url(model: MovieModel) -> str | None:
    """Devuelve el póster como data URL si hay imagen binaria embebida, o la URL original."""
    raw = model.poster_image
    if isinstance(raw, (bytes, bytearray, memoryview)):
        encoded = base64.b64encode(bytes(raw)).decode("ascii")
        return f"data:{model.poster_mime or 'image/avif'};base64,{encoded}"
    return model.poster  # Fallback: URL original (IMDb) para el proxy


def _model_to_domain(model: MovieModel) -> Movie:
    return _build_movie(model, poster=_poster_data_url(model))


def _listing_to_domain(model: MovieModel) -> Movie:
    return _build_movie(
        model,
        poster=model.external_poster_url,
        poster_omitted=bool(model.has_embedded_poster),
    )


def _build_movie(
    model: MovieModel, poster: str | None, poster_omitted: bool = False
) -> Movie:
    return Movie(
        id=str(model.id) if model.id else None,
        title=model.title,
        year=model.year,
        path=model.path,
        filename=model.filename,
        thumbnail=model.thumbnail,
        duration=model.duration,
        size=model.size,
        imdb_id=model.imdb_id,
        plot=model.plot,
        genre=model.genre,
        director=model.director,
        actors=model.actors,
        poster=poster,
        poster_omitted=poster_omitted,
        imdb_rating=model.imdb_rating,
        runtime=model.runtime,
        language=model.language,
        country=model.country,
        awards=model.awards,
        box_office=model.box_office,
        production=model.production,
        codec=model.codec,
        resolution=model.resolution,
        is_optimized=model.is_optimized,
        optimized_profile=model.optimized_profile,
        metadata_source=model.metadata_source,
        trailer_url=model.trailer_url,
        created_at=model.created_at,
    )


def _data_url_to_bytes(
    data_url: str | None,
) -> tuple[bytes | None, str | None]:
    """Convierte data URL a (bytes, mime)."""
    if not data_url or not data_url.startswith("data:"):
        return None, None
    try:
        # data:image/avif;base64,AAAA...
        header, b64 = data_url.split(",", 1)
        mime = header.split(";")[0].split(":")[1]
        return base64.b64decode(b64), mime
    except (ValueError, IndexError):
        logger.warning("Data URL de póster inválida; se descarta", exc_info=True)
        return None, None


def _stored_text_to_image(poster: str | None) -> PosterImage | None:
    """Admite data URL o base64 sin cabecera; una URL externa no es imagen."""
    if not poster or poster.startswith("http"):
        return None
    header, separator, encoded = poster.rpartition(",")
    mime = "image/avif"
    if separator and header.startswith("data:image/"):
        mime = header.removeprefix("data:").split(";")[0]
    try:
        return PosterImage(base64.b64decode(encoded, validate=True), mime)
    except binascii.Error:
        return None


def _domain_to_model(movie: Movie) -> MovieModel:
    model = MovieModel()
    movie_id = id_value(movie.id)
    if movie_id:
        model.id = movie_id
    model.title = movie.title
    model.year = movie.year
    model.path = movie.path
    model.filename = movie.filename
    model.thumbnail = movie.thumbnail
    model.duration = movie.duration
    model.size = movie.size
    model.imdb_id = movie.imdb_id
    model.plot = movie.plot
    model.genre = movie.genre
    model.director = movie.director
    model.actors = movie.actors
    model.poster = movie.poster  # URL original (OMDB) como referencia
    # Poster AVIF embebido
    b64, mime = _data_url_to_bytes(movie.poster)
    model.poster_image = b64
    model.poster_mime = mime
    model.imdb_rating = movie.imdb_rating
    model.runtime = movie.runtime
    model.language = movie.language
    model.country = movie.country
    model.awards = movie.awards
    model.box_office = movie.box_office
    model.production = movie.production
    model.codec = movie.codec
    model.resolution = movie.resolution
    model.is_optimized = movie.is_optimized
    model.optimized_profile = movie.optimized_profile
    model.metadata_source = movie.metadata_source
    model.trailer_url = movie.trailer_url
    return model


_WITHOUT_POSTER = (
    defer(MovieModel.poster, raiseload=True),
    defer(MovieModel.poster_image, raiseload=True),
)
_SORTABLE = frozenset({"title", "year", "created_at"})


class PostgresMovieRepository(
    PostgresRepository, IMovieReader, IMoviePosterReader, IMovieWriter
):
    """Implementación PostgreSQL de IMovieReader e IMovieWriter."""

    def save(self, movie: Movie) -> Movie:
        model = _domain_to_model(movie)
        self._session.add(model)
        self._persist()
        return _model_to_domain(model)

    def update(self, movie: Movie) -> Movie:
        if not movie.id:
            raise ValueError("movie.id es requerido para actualizar")
        model = self._session.get(MovieModel, str(movie.id))
        if model is None:
            raise ValueError(f"Movie {movie.id} no existe")
        model.title = movie.title
        model.year = movie.year
        model.path = movie.path
        model.filename = movie.filename
        model.thumbnail = movie.thumbnail
        model.duration = movie.duration
        model.size = movie.size
        model.imdb_id = movie.imdb_id
        model.plot = movie.plot
        model.genre = movie.genre
        model.director = movie.director
        model.actors = movie.actors
        if not movie.poster_omitted:
            self._apply_poster(model, movie.poster)
        model.imdb_rating = movie.imdb_rating
        model.runtime = movie.runtime
        model.language = movie.language
        model.country = movie.country
        model.awards = movie.awards
        model.box_office = movie.box_office
        model.production = movie.production
        model.codec = movie.codec
        model.resolution = movie.resolution
        model.is_optimized = movie.is_optimized
        model.optimized_profile = movie.optimized_profile
        model.metadata_source = movie.metadata_source
        model.trailer_url = movie.trailer_url
        self._persist()
        return _model_to_domain(model)

    @staticmethod
    def _apply_poster(model: MovieModel, poster: str | None) -> None:
        # Una data URL es la imagen embebida: no reemplaza la URL original.
        if not (poster or "").startswith("data:"):
            model.poster = poster
        model.poster_image, model.poster_mime = _data_url_to_bytes(poster)

    def delete(self, movie_id: str) -> bool:
        model = self._session.get(MovieModel, movie_id)
        if model is None:
            return False
        self._delete_references(movie_id)
        self._session.delete(model)
        self._persist()
        return True

    def _delete_references(self, movie_id: str) -> None:
        """media_id es polimórfico: la base no puede borrar en cascada."""
        for model in (
            ProgressModel,
            FavoriteModel,
            WatchlistItemModel,
            WatchHistoryModel,
        ):
            self._session.query(model).filter(
                model.media_type == MediaType.MOVIE.value, model.media_id == movie_id
            ).delete()
        self._session.query(CommentModel).filter(
            CommentModel.movie_id == movie_id
        ).delete()

    def get_by_id(self, movie_id: str) -> Movie | None:
        model = self._session.get(MovieModel, movie_id)
        return _model_to_domain(model) if model else None

    def get_poster_version(self, movie_id: str) -> str | None:
        updated_at = (
            self._session.query(MovieModel.updated_at)
            .filter(MovieModel.id == movie_id)
            .scalar()
        )
        return updated_at.isoformat() if updated_at else None

    def get_poster(self, movie_id: str) -> PosterImage | None:
        row = (
            self._session.query(
                MovieModel.poster_image, MovieModel.poster_mime, MovieModel.poster
            )
            .filter(MovieModel.id == movie_id)
            .first()
        )
        if row is None:
            return None
        image, mime, text = row
        if image:
            return PosterImage(bytes(image), mime or "image/avif")
        return _stored_text_to_image(text)

    def get_by_imdb_id(self, imdb_id: str) -> Movie | None:
        model = (
            self._session.query(MovieModel)
            .filter(MovieModel.imdb_id == imdb_id)
            .first()
        )
        return _model_to_domain(model) if model else None

    def list_paginated(
        self, limit: int, offset: int, sort: str = "created_at", dir: str = "desc"
    ) -> tuple[list[Movie], int]:
        query = self._session.query(MovieModel).options(*_WITHOUT_POSTER)
        total = query.count()

        # Orden total y determinista: la columna pedida y, ante empates, id.
        # Sin el desempate por id, LIMIT/OFFSET puede repetir filas entre
        # paginas cuando varias peliculas comparten el mismo sort (empates).
        sort_column = getattr(MovieModel, sort if sort in _SORTABLE else "created_at")
        if dir == "desc":
            query = query.order_by(sort_column.desc(), MovieModel.id.desc())
        else:
            query = query.order_by(sort_column.asc(), MovieModel.id.asc())

        models = query.offset(offset).limit(limit).all()
        return [_listing_to_domain(m) for m in models], total

    def get_by_genre(self, genre: str) -> list[Movie]:
        models = self._session.query(MovieModel).filter(MovieModel.genre == genre).all()
        return [_model_to_domain(m) for m in models]

    def get_by_year(self, year: int) -> list[Movie]:
        models = self._session.query(MovieModel).filter(MovieModel.year == year).all()
        return [_model_to_domain(m) for m in models]

    def get_optimized(self) -> list[Movie]:
        models = (
            self._session.query(MovieModel)
            .filter(MovieModel.is_optimized.is_(True))
            .all()
        )
        return [_model_to_domain(m) for m in models]

    def find_by_filename(self, filename: str) -> Movie | None:
        model = (
            self._session.query(MovieModel)
            .filter(MovieModel.filename == filename)
            .first()
        )
        return _model_to_domain(model) if model else None

    def find_by_title_and_year(self, title: str, year: int | None) -> list[Movie]:
        models = (
            self._session.query(MovieModel)
            .filter(
                func.lower(MovieModel.title) == title.lower(), MovieModel.year == year
            )
            .all()
        )
        return [_model_to_domain(m) for m in models]

    def list_by_metadata_source(self, source: str) -> list[Movie]:
        models = (
            self._session.query(MovieModel)
            .filter(MovieModel.metadata_source == source)
            .all()
        )
        return [_model_to_domain(m) for m in models]

    def list_file_refs(self) -> list[CatalogEntryRef]:
        rows = self._session.query(MovieModel.id, MovieModel.title, MovieModel.path)
        return [CatalogEntryRef(str(i), title, path) for i, title, path in rows]

    def get_random(self, limit: int) -> list[Movie]:
        models = (
            self._session.query(MovieModel).order_by(func.random()).limit(limit).all()
        )
        return [_model_to_domain(m) for m in models]

    def get_recent(self, limit: int) -> list[Movie]:
        models = (
            self._session.query(MovieModel)
            .options(*_WITHOUT_POSTER)
            .order_by(MovieModel.created_at.desc())
            .limit(limit)
            .all()
        )
        return [_listing_to_domain(m) for m in models]

    def filter_movies(self, genres: list[str]) -> list[Movie]:
        models = (
            self._session.query(MovieModel).filter(MovieModel.genre.in_(genres)).all()
        )
        return [_model_to_domain(m) for m in models]

    def search_paginated(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Movie], int]:
        q = self._session.query(MovieModel).filter(
            MovieModel.title.icontains(query, autoescape=True)
        )
        q = q.options(*_WITHOUT_POSTER)
        total = q.count()
        models = self._by_title(q).offset(offset).limit(limit).all()
        return [_listing_to_domain(m) for m in models], total

    def list_filtered(
        self, filters: MovieFilter, limit: int, offset: int
    ) -> tuple[list[Movie], int]:
        q = self._session.query(MovieModel)
        if filters.genre:
            q = q.filter(MovieModel.genre == filters.genre)
        if filters.year is not None:
            q = q.filter(MovieModel.year == filters.year)
        if filters.optimized_only:
            q = q.filter(MovieModel.is_optimized.is_(True))
        q = q.options(*_WITHOUT_POSTER)
        total = q.count()
        models = self._by_title(q).offset(offset).limit(limit).all()
        return [_listing_to_domain(m) for m in models], total

    @staticmethod
    def _by_title(query):
        """Orden total: sin él, LIMIT/OFFSET repite u omite filas."""
        return query.order_by(MovieModel.title, MovieModel.id)

    def list_all(self) -> list[Movie]:
        models = self._session.query(MovieModel).all()
        return [_model_to_domain(m) for m in models]

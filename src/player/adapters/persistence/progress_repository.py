"""Adaptador de salida PostgreSQL - Repositorio de progreso"""

from dataclasses import replace
from uuid import UUID

from sqlalchemy import case, or_
from sqlalchemy.dialects import postgresql, sqlite

from src.player.adapters.persistence.progress_model import ProgressModel
from src.player.domain.models import MediaType, Progress
from src.player.domain.ports.out.repositories import (
    IProgressRepository,
    IProgressWriter,
)
from src.shared.exceptions import NotFoundException
from src.shared.kernel.clock import utcnow
from src.shared.persistence.repository_base import PostgresRepository

_KEY = ("user_id", "media_type", "media_id")


def _progress_model_to_domain(model: ProgressModel) -> Progress:
    return Progress(
        id=UUID(model.id) if model.id else None,
        user_id=UUID(model.user_id),
        media_type=MediaType(model.media_type),
        media_id=UUID(model.media_id),
        position=model.position,
        duration=model.duration,
        is_completed=model.is_completed,
        watch_count=model.watch_count,
        last_watched=model.last_watched,
    )


def _progress_values(progress: Progress) -> dict:
    return {
        "user_id": str(progress.user_id),
        "media_type": progress.media_type.value,
        "media_id": str(progress.media_id),
        "position": progress.position,
        "duration": progress.duration,
        "is_completed": progress.is_completed,
        "watch_count": progress.watch_count,
        "last_watched": progress.last_watched,
        "updated_at": utcnow(),
    }


class PostgresProgressRepository(
    PostgresRepository, IProgressRepository, IProgressWriter
):
    """Implementación PostgreSQL de IProgressRepository e IProgressWriter."""

    def save(self, progress: Progress) -> Progress:
        """Inserta o actualiza en una sola sentencia: segura ante concurrencia."""
        dialect = self._session.get_bind().dialect.name
        insert = sqlite.insert if dialect == "sqlite" else postgresql.insert
        values = _progress_values(progress)
        statement = insert(ProgressModel).values(**values)
        updates = {k: v for k, v in values.items() if k not in _KEY}
        # Una escritura concurrente atrasada no deshace lo ya visto.
        updates["is_completed"] = or_(
            ProgressModel.is_completed, statement.excluded.is_completed
        )
        updates["watch_count"] = case(
            (
                ProgressModel.watch_count > statement.excluded.watch_count,
                ProgressModel.watch_count,
            ),
            else_=statement.excluded.watch_count,
        )
        upsert = statement.on_conflict_do_update(
            index_elements=list(_KEY), set_=updates
        ).returning(ProgressModel)
        model = self._session.scalars(
            upsert, execution_options={"populate_existing": True}
        ).one()
        saved = _progress_model_to_domain(model)
        self._persist()
        return saved

    def get_by_user_and_media(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> Progress | None:
        model = (
            self._session.query(ProgressModel)
            .filter(ProgressModel.user_id == user_id)
            .filter(ProgressModel.media_type == media_type.value)
            .filter(ProgressModel.media_id == media_id)
            .first()
        )
        return _progress_model_to_domain(model) if model else None

    def find_by_user(self, user_id: str) -> list[Progress]:
        models = (
            self._session.query(ProgressModel)
            .filter(ProgressModel.user_id == user_id)
            .all()
        )
        return [_progress_model_to_domain(m) for m in models]

    def find_in_progress(self, user_id: str) -> list[Progress]:
        models = (
            self._session.query(ProgressModel)
            .filter(ProgressModel.user_id == user_id)
            .filter(ProgressModel.position > 0)
            .filter(ProgressModel.is_completed.is_(False))
            .all()
        )
        return [_progress_model_to_domain(m) for m in models]

    def mark_completed(self, progress: Progress) -> Progress:
        model = self._session.get(ProgressModel, str(progress.id))
        if model is None:
            raise NotFoundException("Progress not found")
        model.is_completed = True
        model.position = model.duration
        completed = replace(
            _progress_model_to_domain(model),
            is_completed=True,
            position=model.duration,
        )
        self._persist()
        return completed

    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> None:
        self._session.query(ProgressModel).filter(
            ProgressModel.user_id == user_id,
            ProgressModel.media_type == media_type.value,
            ProgressModel.media_id == media_id,
        ).delete()
        self._persist()

    def get_movie_progress_percents(self, user_id: str) -> dict[str, int]:
        """Porcentaje visto de cada película que el usuario tiene a medias."""
        return {
            str(p.media_id): int(p.percentage())
            for p in self.find_in_progress(user_id)
            if p.media_type == MediaType.MOVIE and p.is_resumable()
        }

    def get_watched_movie_ids(self, user_id: str) -> set[str]:
        """Devuelve IDs de películas completadas (is_completed=True) para un usuario."""
        return self._completed_ids(user_id, MediaType.MOVIE)

    def get_watched_serie_ids(self, user_id: str) -> set[str]:
        """Devuelve IDs de series completadas (is_completed=True) para un usuario."""
        return self._completed_ids(user_id, MediaType.SERIE)

    def _completed_ids(self, user_id: str, media_type: MediaType) -> set[str]:
        rows = (
            self._session.query(ProgressModel.media_id)
            .filter(ProgressModel.user_id == user_id)
            .filter(ProgressModel.media_type == media_type.value)
            .filter(ProgressModel.is_completed.is_(True))
            .all()
        )
        return {str(row[0]) for row in rows}

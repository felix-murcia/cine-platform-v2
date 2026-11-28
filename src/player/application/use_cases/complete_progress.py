"""Caso de uso: marcar como completado un contenido ya empezado."""

from src.player.domain.models import MediaType, Progress
from src.player.domain.ports.out.repositories import IProgressRepository


class CompleteProgressUseCase:
    def __init__(self, progress_repository: IProgressRepository):
        self._progress_repository = progress_repository

    def execute(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> Progress | None:
        """Devuelve None si el usuario no tiene progreso de ese contenido."""
        progress = self._progress_repository.get_by_user_and_media(
            user_id, media_type, media_id
        )
        if progress is None:
            return None
        return self._progress_repository.mark_completed(progress)

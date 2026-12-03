"""Caso de uso: dejar un contenido como nunca visto (Tarea 16)."""

from src.player.domain.models import MediaType
from src.player.domain.ports.out.repositories import IProgressRepository


class UnwatchUseCase:
    def __init__(self, progress_repository: IProgressRepository):
        self._progress_repository = progress_repository

    def execute(self, user_id: str, media_type: MediaType, media_id: str) -> None:
        """Borra la marca de visto y el punto de reproducción."""
        self._progress_repository.delete(user_id, media_type, media_id)

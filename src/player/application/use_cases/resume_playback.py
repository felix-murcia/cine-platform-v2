"""Caso de uso US-010: Reanudar reproducción"""

from dataclasses import dataclass

from src.player.domain.models import MediaType
from src.player.domain.ports.out.repositories import IProgressRepository
from src.shared.exceptions import ValidationException


@dataclass(frozen=True)
class ResumePoint:
    """Punto de reanudación de una reproducción."""

    position: int = 0
    is_completed: bool = False
    can_resume: bool = False


class ResumePlaybackUseCase:
    """Determina desde dónde reanudar la reproducción."""

    def __init__(self, progress_repository: IProgressRepository):
        self._progress_repository = progress_repository

    def execute(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> ResumePoint:
        """
        Recupera el punto de reanudación del contenido.

        - Sin progreso: comienza en 0 y no se reanuda.
        - En curso: devuelve la última posición y permite reanudar.
        - Finalizado: se detecta y se reinicia en 0.

        Args:
            user_id: Usuario autenticado.
            media_type: Tipo de contenido.
            media_id: Identificador del contenido.

        Returns:
            Punto de reanudación.

        Raises:
            ValueError: si algún identificador está vacío.
        """
        user_id = (user_id or "").strip()
        media_id = (media_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")
        if not media_id:
            raise ValidationException("media_id no puede estar vacío")

        progress = self._progress_repository.get_by_user_and_media(
            user_id, media_type, media_id
        )
        if progress is None:
            return ResumePoint()

        if progress.is_completed:
            return ResumePoint(position=0, is_completed=True, can_resume=False)

        return ResumePoint(
            position=progress.position,
            is_completed=False,
            can_resume=progress.position > 0,
        )

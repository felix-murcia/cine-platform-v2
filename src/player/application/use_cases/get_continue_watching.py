"""Caso de uso US-011: Consultar reproducciones en curso"""

from datetime import datetime
from typing import cast

from src.player.domain.models import Progress
from src.player.domain.ports.out.repositories import IProgressRepository
from src.shared.exceptions import ValidationException


class GetContinueWatchingUseCase:
    """Lista los contenidos iniciados y no terminados de un usuario."""

    def __init__(self, progress_repository: IProgressRepository):
        self._progress_repository = progress_repository

    def execute(self, user_id: str) -> list[Progress]:
        """
        Recupera los contenidos en curso, ordenados por actividad reciente.

        Args:
            user_id: Usuario autenticado.

        Returns:
            Progresos iniciados (posición > 0), no completados y con marca
            temporal, ordenados de más reciente a más antiguo.

        Raises:
            ValueError: si el usuario está vacío.
        """
        user_id = (user_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")

        items = self._progress_repository.find_in_progress(user_id)
        candidates = [
            progress
            for progress in items
            if progress.position > 0
            and not progress.is_completed
            and progress.last_watched is not None
        ]
        return sorted(
            candidates,
            key=lambda progress: cast(datetime, progress.last_watched),
            reverse=True,
        )

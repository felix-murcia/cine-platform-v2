"""Caso de uso US-013: Consultar historial"""

from src.shared.exceptions import ValidationException
from src.watchlist.domain.models import WatchHistory
from src.watchlist.domain.ports.out.repositories import IWatchHistoryRepository


class GetWatchHistoryUseCase:
    """Lista el historial de visualización de un usuario."""

    def __init__(self, watch_history_repository: IWatchHistoryRepository):
        self._watch_history_repository = watch_history_repository

    def execute(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[WatchHistory]:
        """
        Recupera el historial de reproducciones reales de un usuario.

        Args:
            user_id: Usuario autenticado.
            limit: Máximo de entradas; sin él se devuelven todas.
            offset: Entradas que se omiten desde el principio.

        Returns:
            Entradas de historial asociadas al usuario.

        Raises:
            ValueError: si el identificador de usuario está vacío.
        """
        user_id = (user_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")

        return self._watch_history_repository.find_by_user(
            user_id, limit=limit, offset=offset
        )

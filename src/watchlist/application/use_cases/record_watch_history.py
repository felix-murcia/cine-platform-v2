"""Caso de uso US-014: Registrar actividad de visualización"""
from typing import Optional

from src.watchlist.domain.models import WatchHistory
from src.watchlist.domain.ports.out.repositories import IWatchHistoryRepository


class RecordWatchHistoryUseCase:
    """Registra un evento de visualización en el historial."""

    def __init__(self, watch_history_repository: IWatchHistoryRepository):
        self._watch_history_repository = watch_history_repository

    def execute(self, history: WatchHistory) -> WatchHistory:
        """
        Registra un evento de visualización.

        Valida consistencia de datos antes de persistir:
        - `media_id` no puede estar vacío.
        - `duration_watched` debe ser >= 0.

        Args:
            history: Evento de visualización a registrar.

        Returns:
            Evento persistido.

        Raises:
            ValueError: si los datos son inconsistentes.
        """
        self._validate(history)
        return self._watch_history_repository.save(history)

    @staticmethod
    def _validate(history: WatchHistory) -> None:
        if not (history.media_id or "").strip():
            raise ValueError("media_id no puede estar vacío")
        if history.duration_watched < 0:
            raise ValueError("duration_watched no puede ser negativo")
"""Caso de uso: Añadir contenido al watchlist (guardar para ver después)."""
from typing import Optional

from src.watchlist.domain.exceptions import WatchlistItemAlreadyExistsException
from src.watchlist.domain.models import WatchlistItem, MediaType
from src.watchlist.domain.ports.out.repositories import IWatchlistRepository


class AddToWatchlistUseCase:
    """Marca contenido para ver después, evitando duplicados."""

    def __init__(self, watchlist_repository: IWatchlistRepository):
        self._watchlist_repository = watchlist_repository

    def execute(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> Optional[WatchlistItem]:
        """
        Añade contenido al watchlist.

        Si ya está en el watchlist, no crea duplicados y devuelve None.

        Args:
            user_id: Usuario autenticado.
            media_type: Tipo de contenido.
            media_id: Identificador del contenido.

        Returns:
            WatchlistItem creado, o None si ya existía.

        Raises:
            ValueError: si algún identificador está vacío.
        """
        user_id = (user_id or "").strip()
        media_id = (media_id or "").strip()
        if not user_id:
            raise ValueError("user_id no puede estar vacío")
        if not media_id:
            raise ValueError("media_id no puede estar vacío")

        if self._watchlist_repository.is_in_watchlist(
            user_id, media_type, media_id
        ):
            return None

        item = WatchlistItem(
            user_id=user_id,
            media_type=media_type,
            media_id=media_id,
        )
        try:
            return self._watchlist_repository.save(item)
        except WatchlistItemAlreadyExistsException:
            # Carrera entre el is_in_watchlist anterior y el INSERT.
            return None

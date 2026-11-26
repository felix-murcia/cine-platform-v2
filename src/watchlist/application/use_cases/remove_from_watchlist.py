"""Caso de uso: Eliminar contenido del watchlist."""

from src.shared.exceptions import ValidationException
from src.watchlist.domain.models import MediaType
from src.watchlist.domain.ports.out.repositories import IWatchlistRepository


class RemoveFromWatchlistUseCase:
    """Elimina contenido del watchlist."""

    def __init__(self, watchlist_repository: IWatchlistRepository):
        self._watchlist_repository = watchlist_repository

    def execute(self, user_id: str, media_type: MediaType, media_id: str) -> bool:
        """
        Elimina un elemento del watchlist.

        Args:
            user_id: Usuario autenticado.
            media_type: Tipo de contenido.
            media_id: Identificador del contenido.

        Returns:
            True si se eliminó, False si no existía.

        Raises:
            ValueError: si algún identificador está vacío.
        """
        user_id = (user_id or "").strip()
        media_id = (media_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")
        if not media_id:
            raise ValidationException("media_id no puede estar vacío")

        return self._watchlist_repository.delete(user_id, media_type, media_id)

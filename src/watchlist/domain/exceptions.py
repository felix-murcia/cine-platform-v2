"""Excepciones del dominio de watchlist"""
from typing import Optional

from src.shared.exceptions import DomainException
from src.shared.kernel import MediaType


class FavoriteAlreadyExistsException(DomainException):
    """El contenido ya estaba marcado como favorito por el usuario.

    Se lanza cuando la inserción choca con el constraint único
    ``(user_id, media_type, media_id)``: otra petición concurrente creó la
    fila después de la comprobación previa del caso de uso.
    """

    def __init__(
        self,
        user_id: str,
        media_type: MediaType,
        media_id: str,
        entity_id: Optional[str] = None,
    ) -> None:
        self.user_id = user_id
        self.media_type = media_type
        self.media_id = media_id
        self.entity_id = entity_id
        super().__init__(
            f"Favorite already exists for user '{user_id}' "
            f"({media_type.value}, {media_id})"
        )


class WatchlistItemAlreadyExistsException(DomainException):
    """El contenido ya estaba en el watchlist del usuario.

    Se lanza cuando la inserción choca con el constraint único
    ``(user_id, media_type, media_id)`` de la tabla watchlist_items.
    """

    def __init__(
        self,
        user_id: str,
        media_type: MediaType,
        media_id: str,
        entity_id: Optional[str] = None,
    ) -> None:
        self.user_id = user_id
        self.media_type = media_type
        self.media_id = media_id
        self.entity_id = entity_id
        super().__init__(
            f"Watchlist item already exists for user '{user_id}' "
            f"({media_type.value}, {media_id})"
        )

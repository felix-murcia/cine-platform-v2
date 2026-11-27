"""Caso de uso US-017: Consultar favoritos"""

from src.shared.exceptions import ValidationException
from src.watchlist.domain.models import Favorite
from src.watchlist.domain.ports.out.repositories import IFavoriteRepository


class GetFavoritesUseCase:
    """Lista los favoritos de un usuario."""

    def __init__(self, favorite_repository: IFavoriteRepository):
        self._favorite_repository = favorite_repository

    def execute(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[Favorite]:
        """
        Recupera los favoritos de un usuario.

        Args:
            user_id: Usuario autenticado.
            limit: Máximo de entradas; sin él se devuelven todas.
            offset: Entradas que se omiten desde el principio.

        Returns:
            Favoritos del usuario (vacío si no tiene).

        Raises:
            ValueError: si el identificador de usuario está vacío.
        """
        user_id = (user_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")

        return self._favorite_repository.find_by_user(
            user_id, limit=limit, offset=offset
        )

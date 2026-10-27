"""Caso de uso US-017: Consultar favoritos"""
from typing import List

from src.watchlist.domain.models import Favorite
from src.watchlist.domain.ports.out.repositories import IFavoriteRepository


class GetFavoritesUseCase:
    """Lista los favoritos de un usuario."""

    def __init__(self, favorite_repository: IFavoriteRepository):
        self._favorite_repository = favorite_repository

    def execute(self, user_id: str) -> List[Favorite]:
        """
        Recupera los favoritos de un usuario.

        Args:
            user_id: Usuario autenticado.

        Returns:
            Favoritos del usuario (vacío si no tiene).

        Raises:
            ValueError: si el identificador de usuario está vacío.
        """
        user_id = (user_id or "").strip()
        if not user_id:
            raise ValueError("user_id no puede estar vacío")

        return self._favorite_repository.find_by_user(user_id)
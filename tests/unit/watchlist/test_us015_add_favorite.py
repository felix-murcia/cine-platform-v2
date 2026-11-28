"""Tests TDD para US-015: Añadir favorito"""
from uuid import UUID
import pytest

from src.watchlist.application.use_cases.add_favorite import AddFavoriteUseCase
from src.watchlist.domain.exceptions import FavoriteAlreadyExistsException
from src.watchlist.domain.models import MediaType, Favorite


class FakeFavoriteRepository:
    def __init__(self, is_fav=False, save_error=None):
        self._is_fav = is_fav
        self._save_error = save_error
        self.saved = []
        self.is_favorite_calls = []

    def is_favorite(self, user_id, media_type, media_id):
        self.is_favorite_calls.append((user_id, media_type, media_id))
        return self._is_fav

    def save(self, favorite):
        if self._save_error is not None:
            raise self._save_error
        self.saved.append(favorite)
        return favorite


class TestUS015AddFavorite:
    """US-015 - Añadir favorito"""

    def test_adds_favorite_when_not_exists(self):
        """RED: El contenido se añade cuando no es favorito aún"""
        repo = FakeFavoriteRepository(is_fav=False)
        use_case = AddFavoriteUseCase(repo)

        result = use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5")

        assert result is not None
        assert result.media_type == MediaType.MOVIE
        assert result.media_id == UUID("3d4a9211-b6b7-5762-87fc-5426f3662be5")
        assert len(repo.saved) == 1

    def test_no_duplicate_on_add_twice(self):
        """RED: No se generan duplicados si ya es favorito"""
        repo = FakeFavoriteRepository(is_fav=True)
        use_case = AddFavoriteUseCase(repo)

        result = use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5")

        assert result is None
        assert repo.saved == []

    def test_checks_before_saving(self):
        """RED: Se consulta existencia antes de guardar"""
        repo = FakeFavoriteRepository(is_fav=False)
        use_case = AddFavoriteUseCase(repo)

        use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5")

        assert repo.is_favorite_calls == [("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5")]

    def test_returns_none_when_save_detects_concurrent_duplicate(self):
        """RED: si el INSERT choca con el unique, no se propaga el error.

        `is_favorite` puede devolver False a dos peticiones simultaneas; la
        segunda choca con el constraint unique al guardar. El caso de uso lo
        trata como "ya existe" (409 en la ruta), no como 500.
        """
        repo = FakeFavoriteRepository(
            is_fav=False,
            save_error=FavoriteAlreadyExistsException(
                "b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5"
            ),
        )
        use_case = AddFavoriteUseCase(repo)

        result = use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5")

        assert result is None
        assert repo.is_favorite_calls == [("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5")]

    def test_rejects_empty_identifiers(self):
        """RED: Sin identificadores no hay favorito"""
        repo = FakeFavoriteRepository(is_fav=False)
        use_case = AddFavoriteUseCase(repo)

        try:
            use_case.execute("", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

        try:
            use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "   ")
            assert False, "Debe rechazar media_id vacío"
        except ValueError:
            pass

        assert repo.saved == []
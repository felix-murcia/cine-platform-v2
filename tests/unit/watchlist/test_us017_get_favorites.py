"""Tests TDD para US-017: Consultar favoritos"""
from src.watchlist.application.use_cases.get_favorites import GetFavoritesUseCase
from src.watchlist.domain.models import Favorite, MediaType


class FakeFavoriteRepository:
    def __init__(self, items):
        self._items = items
        self.calls = []

    def find_by_user(self, user_id, limit=None, offset=None):
        self.page = (limit, offset)
        self.calls.append(user_id)
        return self._items


class TestUS017GetFavorites:
    """US-017 - Consultar favoritos"""

    def test_returns_user_favorites(self):
        """RED: Solo se muestran favoritos del usuario autenticado"""
        items = [Favorite(user_id="user-1", media_type=MediaType.MOVIE, media_id="m1")]
        use_case = GetFavoritesUseCase(FakeFavoriteRepository(items))

        result = use_case.execute("user-1")

        assert len(result) == 1
        assert result[0].media_id == "m1"

    def test_consistent_with_stored_data(self):
        """RED: El listado coincide con lo almacenado"""
        items = [
            Favorite(user_id="u", media_type=MediaType.MOVIE, media_id="m1"),
            Favorite(user_id="u", media_type=MediaType.EPISODE, media_id="s1"),
        ]
        use_case = GetFavoritesUseCase(FakeFavoriteRepository(items))

        result = use_case.execute("u")

        assert [f.media_id for f in result] == ["m1", "s1"]

    def test_empty_for_user_without_favorites(self):
        """RED: Sin favoritos devuelve lista vacía"""
        use_case = GetFavoritesUseCase(FakeFavoriteRepository([]))

        assert use_case.execute("user-1") == []

    def test_rejects_empty_user(self):
        """RED: Sin usuario no hay favoritos"""
        use_case = GetFavoritesUseCase(FakeFavoriteRepository([]))

        try:
            use_case.execute("")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

    def test_forwards_pagination(self):
        repo = FakeFavoriteRepository([])

        GetFavoritesUseCase(repo).execute("user-1", limit=5, offset=10)

        assert repo.page == (5, 10)

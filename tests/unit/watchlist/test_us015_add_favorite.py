"""Tests TDD para US-015: Añadir favorito"""
from src.watchlist.application.use_cases.add_favorite import AddFavoriteUseCase
from src.watchlist.domain.models import MediaType, Favorite


class FakeFavoriteRepository:
    def __init__(self, is_fav=False):
        self._is_fav = is_fav
        self.saved = []
        self.is_favorite_calls = []

    def is_favorite(self, user_id, media_type, media_id):
        self.is_favorite_calls.append((user_id, media_type, media_id))
        return self._is_fav

    def save(self, favorite):
        self.saved.append(favorite)
        return favorite


class TestUS015AddFavorite:
    """US-015 - Añadir favorito"""

    def test_adds_favorite_when_not_exists(self):
        """RED: El contenido se añade cuando no es favorito aún"""
        repo = FakeFavoriteRepository(is_fav=False)
        use_case = AddFavoriteUseCase(repo)

        result = use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert result is not None
        assert result.media_type == MediaType.MOVIE
        assert result.media_id == "movie-1"
        assert len(repo.saved) == 1

    def test_no_duplicate_on_add_twice(self):
        """RED: No se generan duplicados si ya es favorito"""
        repo = FakeFavoriteRepository(is_fav=True)
        use_case = AddFavoriteUseCase(repo)

        result = use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert result is None
        assert repo.saved == []

    def test_checks_before_saving(self):
        """RED: Se consulta existencia antes de guardar"""
        repo = FakeFavoriteRepository(is_fav=False)
        use_case = AddFavoriteUseCase(repo)

        use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert repo.is_favorite_calls == [("user-1", MediaType.MOVIE, "movie-1")]

    def test_rejects_empty_identifiers(self):
        """RED: Sin identificadores no hay favorito"""
        repo = FakeFavoriteRepository(is_fav=False)
        use_case = AddFavoriteUseCase(repo)

        try:
            use_case.execute("", MediaType.MOVIE, "movie-1")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

        try:
            use_case.execute("user-1", MediaType.MOVIE, "   ")
            assert False, "Debe rechazar media_id vacío"
        except ValueError:
            pass

        assert repo.saved == []
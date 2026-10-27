"""Tests TDD para US-016: Eliminar favorito"""
from src.watchlist.application.use_cases.remove_favorite import RemoveFavoriteUseCase
from src.watchlist.domain.models import MediaType


class FakeFavoriteRepository:
    def __init__(self, deleted=True):
        self._deleted = deleted
        self.delete_calls = []

    def delete(self, user_id, media_type, media_id):
        self.delete_calls.append((user_id, media_type, media_id))
        return self._deleted


class TestUS016RemoveFavorite:
    """US-016 - Eliminar favorito"""

    def test_removes_favorite(self):
        """RED: El elemento desaparece de favoritos"""
        repo = FakeFavoriteRepository(deleted=True)
        use_case = RemoveFavoriteUseCase(repo)

        result = use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert result is True
        assert repo.delete_calls == [("user-1", MediaType.MOVIE, "movie-1")]

    def test_returns_false_when_not_favorite(self):
        """RED: Si no era favorito, la acción no tuvo efecto"""
        repo = FakeFavoriteRepository(deleted=False)
        use_case = RemoveFavoriteUseCase(repo)

        result = use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert result is False

    def test_action_is_persistent(self):
        """RED: La eliminación se propaga al repositorio (persistente)"""
        repo = FakeFavoriteRepository(deleted=True)
        use_case = RemoveFavoriteUseCase(repo)

        use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert len(repo.delete_calls) == 1

    def test_rejects_empty_identifiers(self):
        """RED: Sin identificadores no hay eliminación"""
        repo = FakeFavoriteRepository(deleted=True)
        use_case = RemoveFavoriteUseCase(repo)

        try:
            use_case.execute("", MediaType.MOVIE, "movie-1")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

        try:
            use_case.execute("user-1", MediaType.MOVIE, "")
            assert False, "Debe rechazar media_id vacío"
        except ValueError:
            pass
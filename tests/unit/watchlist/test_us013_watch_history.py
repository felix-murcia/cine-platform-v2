"""Tests TDD para US-013: Consultar historial"""
from src.watchlist.application.use_cases.get_watch_history import GetWatchHistoryUseCase
from src.watchlist.domain.models import MediaType, WatchHistory


class FakeWatchHistoryRepository:
    def __init__(self, items):
        self._items = items
        self.calls = []

    def find_by_user(self, user_id, limit=None, offset=None):
        self.page = (limit, offset)
        self.calls.append(user_id)
        return self._items


class TestUS013WatchHistory:
    """US-013 - Consultar historial"""

    def test_returns_completed_watches(self):
        """RED: El historial debe reflejar reproducciones reales (completadas)"""
        items = [
            WatchHistory(media_type=MediaType.MOVIE, media_id="m1", watch_date=None),
            WatchHistory(media_type=MediaType.EPISODE, media_id="s1", watch_date=None),
        ]
        use_case = GetWatchHistoryUseCase(FakeWatchHistoryRepository(items))

        result = use_case.execute("user-1")

        assert len(result) == 2

    def test_only_returns_authenticated_user_history(self):
        """RED: El historial está asociado al usuario autenticado"""
        repo = FakeWatchHistoryRepository([])
        use_case = GetWatchHistoryUseCase(repo)

        use_case.execute("user-42")

        assert repo.calls == ["user-42"]

    def test_empty_history(self):
        """RED: Sin historial devuelve lista vacía"""
        use_case = GetWatchHistoryUseCase(FakeWatchHistoryRepository([]))

        assert use_case.execute("user-1") == []

    def test_rejects_empty_user(self):
        """RED: Sin usuario no hay historial"""
        use_case = GetWatchHistoryUseCase(FakeWatchHistoryRepository([]))

        try:
            use_case.execute("")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

    def test_forwards_pagination(self):
        repo = FakeWatchHistoryRepository([])

        GetWatchHistoryUseCase(repo).execute("user-1", limit=5, offset=10)

        assert repo.page == (5, 10)

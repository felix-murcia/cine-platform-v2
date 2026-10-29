"""Tests TDD para US-014: Registrar actividad"""
from src.watchlist.application.use_cases.record_watch_history import RecordWatchHistoryUseCase
from src.watchlist.domain.models import MediaType


class FakeWatchHistoryRepository:
    def __init__(self):
        self.saved = []

    def save(self, history):
        self.saved.append(history)
        return history

    def find_by_user(self, user_id):
        return []


class TestUS014RecordActivity:
    """US-014 - Registrar actividad"""

    def test_records_watch_event(self):
        """RED: Los eventos de visualización se registran correctamente"""
        repo = FakeWatchHistoryRepository()
        use_case = RecordWatchHistoryUseCase(repo)

        result = use_case.execute("u1", MediaType.MOVIE, "m1", 850)

        assert result.media_type == MediaType.MOVIE
        assert result.media_id == "m1"
        assert result.duration_watched == 850
        assert result.user_id == "u1"
        assert len(repo.saved) == 1

    def test_data_is_consistent(self):
        """RED: Los datos deben ser consistentes (duración no negativa)"""
        repo = FakeWatchHistoryRepository()
        use_case = RecordWatchHistoryUseCase(repo)

        try:
            use_case.execute("u1", MediaType.EPISODE, "s1e2", -10)
            assert False, "Debe rechazar duración negativa"
        except ValueError:
            pass

        assert repo.saved == []

    def test_rejects_empty_identifiers(self):
        """RED: Sin usuario o medio no hay evento válido"""
        repo = FakeWatchHistoryRepository()
        use_case = RecordWatchHistoryUseCase(repo)

        try:
            use_case.execute("u1", MediaType.MOVIE, "", 0)
            assert False, "Debe rechazar media_id vacío"
        except ValueError:
            pass

        assert repo.saved == []

        try:
            use_case.execute("", MediaType.MOVIE, "m1", 0)
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

        assert repo.saved == []

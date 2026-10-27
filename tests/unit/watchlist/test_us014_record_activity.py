"""Tests TDD para US-014: Registrar actividad"""
from datetime import datetime

from src.watchlist.application.use_cases.record_watch_history import RecordWatchHistoryUseCase
from src.watchlist.domain.models import MediaType, WatchHistory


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

        now = datetime.now()
        history = WatchHistory(
            media_type=MediaType.MOVIE,
            media_id="m1",
            watch_date=now,
            duration_watched=850,
        )

        result = use_case.execute(history)

        assert result.media_type == MediaType.MOVIE
        assert result.media_id == "m1"
        assert result.duration_watched == 850
        assert len(repo.saved) == 1

    def test_data_is_consistent(self):
        """RED: Los datos deben ser consistentes (positivos, timestamps válidos)"""
        repo = FakeWatchHistoryRepository()
        use_case = RecordWatchHistoryUseCase(repo)

        history = WatchHistory(
            media_type=MediaType.EPISODE,
            media_id="s1e2",
            duration_watched=-10,  # inválido
        )

        try:
            use_case.execute(history)
            assert False, "Debe rechazar duración negativa"
        except ValueError:
            pass

        assert repo.saved == []

    def test_rejects_empty_identifiers(self):
        """RED: Sin medio o usuario no hay evento válido"""
        repo = FakeWatchHistoryRepository()
        use_case = RecordWatchHistoryUseCase(repo)

        history = WatchHistory(media_type=MediaType.MOVIE, media_id="")

        try:
            use_case.execute(history)
            assert False, "Debe rechazar media_id vacío"
        except ValueError:
            pass

        assert repo.saved == []
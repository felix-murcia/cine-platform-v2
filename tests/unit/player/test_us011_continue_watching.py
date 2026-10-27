"""Tests TDD para US-011: Consultar reproducciones en curso"""
from datetime import datetime, timedelta

from src.player.application.use_cases.get_continue_watching import (
    GetContinueWatchingUseCase,
)
from src.player.domain.models import MediaType, Progress


class FakeProgressRepository:
    def __init__(self, items):
        self._items = items
        self.calls = []

    def find_in_progress(self, user_id):
        self.calls.append(user_id)
        return self._items


class TestUS011ContinueWatching:
    """US-011 - Consultar reproducciones en curso"""

    def test_returns_only_started_content(self):
        """RED: Solo aparecen contenidos iniciados y no terminados"""
        now = datetime.now()
        items = [
            Progress(position=100, duration=1000, last_watched=now),
            Progress(position=0, duration=1000, last_watched=now),      # no iniciado
            Progress(
                position=1000, duration=1000, is_completed=True, last_watched=now
            ),  # terminado
        ]
        use_case = GetContinueWatchingUseCase(FakeProgressRepository(items))

        result = use_case.execute("user-1")

        assert len(result) == 1
        assert result[0].position == 100

    def test_orders_by_last_watched_desc(self):
        """RED: El listado debe ordenarse por actividad reciente"""
        now = datetime.now()
        older = Progress(position=10, duration=100, last_watched=now - timedelta(days=2))
        newer = Progress(position=20, duration=100, last_watched=now)
        use_case = GetContinueWatchingUseCase(
            FakeProgressRepository([older, newer])
        )

        result = use_case.execute("user-1")

        assert result[0].position == 20

    def test_ignores_items_without_last_watched(self):
        """RED: Sin marca temporal no puede ordenarse como reciente"""
        items = [Progress(position=50, duration=100, last_watched=None)]
        use_case = GetContinueWatchingUseCase(FakeProgressRepository(items))

        result = use_case.execute("user-1")

        assert result == []

    def test_rejects_empty_user(self):
        """RED: Sin usuario no hay listado"""
        use_case = GetContinueWatchingUseCase(FakeProgressRepository([]))

        try:
            use_case.execute("   ")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass
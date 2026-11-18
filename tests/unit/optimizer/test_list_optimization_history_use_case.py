"""Tests unitarios para ListOptimizationHistoryUseCase."""
from datetime import datetime
from unittest.mock import MagicMock

from src.optimizer.domain.models import OptimizationHistoryEntry
from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


def _entry(entry_id: str) -> OptimizationHistoryEntry:
    return OptimizationHistoryEntry(
        id=entry_id,
        job_id="job-" + entry_id,
        status="completed",
        created_at=datetime(2026, 1, 1),
        movie_name="Movie",
        profile="balanced",
    )


class TestListOptimizationHistoryUseCase:
    def test_devuelve_historial_paginado_con_limit_offset(self):
        from src.optimizer.application.use_cases.list_optimization_history import (
            ListOptimizationHistoryUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.list_entries.return_value = [_entry("2"), _entry("3")]

        result = ListOptimizationHistoryUseCase(repo).execute(limit=2, offset=1)

        repo.list_entries.assert_called_once_with(limit=2, offset=1)
        assert [r["id"] for r in result] == ["2", "3"]
        assert all("status" in r and "progress" in r for r in result)

    def test_devuelve_todo_sin_limit_offset(self):
        from src.optimizer.application.use_cases.list_optimization_history import (
            ListOptimizationHistoryUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.list_entries.return_value = [_entry("1"), _entry("2"), _entry("3")]

        result = ListOptimizationHistoryUseCase(repo).execute()

        repo.list_entries.assert_called_once_with(limit=None, offset=None)
        assert len(result) == 3

    def test_devuelve_lista_vacia(self):
        from src.optimizer.application.use_cases.list_optimization_history import (
            ListOptimizationHistoryUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.list_entries.return_value = []

        assert ListOptimizationHistoryUseCase(repo).execute(limit=10, offset=0) == []

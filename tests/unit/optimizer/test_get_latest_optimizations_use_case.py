"""Tests unitarios para GetLatestOptimizationsUseCase."""
from datetime import datetime
from unittest.mock import MagicMock

from src.optimizer.domain.models import OptimizationHistoryEntry
from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


def _entry(i: int) -> OptimizationHistoryEntry:
    return OptimizationHistoryEntry(
        id=str(i),
        job_id=f"job-{i}",
        status="completed",
        created_at=datetime(2026, 1, 1),
    )


class TestGetLatestOptimizationsUseCase:
    def test_devuelve_ultimas_10(self):
        from src.optimizer.application.use_cases.get_latest_optimizations import (
            GetLatestOptimizationsUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.list_entries.return_value = [_entry(i) for i in range(10)]

        result = GetLatestOptimizationsUseCase(repo).execute()

        assert len(result) == 10
        repo.list_entries.assert_called_once_with(limit=10, offset=0)

    def test_devuelve_todos_si_menos_de_10(self):
        from src.optimizer.application.use_cases.get_latest_optimizations import (
            GetLatestOptimizationsUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.list_entries.return_value = [_entry(i) for i in range(3)]

        result = GetLatestOptimizationsUseCase(repo).execute()

        assert len(result) == 3

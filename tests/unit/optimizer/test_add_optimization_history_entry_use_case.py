"""Tests unitarios para AddOptimizationHistoryEntryUseCase."""
from datetime import datetime
from unittest.mock import MagicMock

from src.optimizer.domain.models import OptimizationHistoryEntry
from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


class TestAddOptimizationHistoryEntryUseCase:
    def test_anade_entrada_al_historial(self):
        from src.optimizer.application.use_cases.add_optimization_history_entry import (
            AddOptimizationHistoryEntryUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.add.side_effect = lambda e: e

        result = AddOptimizationHistoryEntryUseCase(repo).execute(
            movie_id="movie-1",
            status="completed",
            profile="high_quality",
            progress=100.0,
        )

        repo.add.assert_called_once()
        arg = repo.add.call_args[0][0]
        assert isinstance(arg, OptimizationHistoryEntry)
        assert arg.movie_name == "movie-1"
        assert arg.status == "completed"
        assert arg.profile == "high_quality"
        assert result["status"] == "completed"
        assert result["profile"] == "high_quality"

    def test_valores_por_defecto(self):
        from src.optimizer.application.use_cases.add_optimization_history_entry import (
            AddOptimizationHistoryEntryUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.add.side_effect = lambda e: e

        AddOptimizationHistoryEntryUseCase(repo).execute(movie_id="movie-2")

        arg = repo.add.call_args[0][0]
        assert arg.status == "completed"
        assert arg.profile == "balanced"

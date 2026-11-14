"""Tests unitarios para AddOptimizationHistoryEntryUseCase (RED)."""
from unittest.mock import MagicMock

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue


class TestAddOptimizationHistoryEntryUseCase:
    def test_anade_entrada_al_historial(self):
        from src.optimizer.application.use_cases.add_optimization_history_entry import (
            AddOptimizationHistoryEntryUseCase,
        )
        job = OptimizationJob(
            movie_id="movie-1", status="completed", profile="high_quality"
        )
        job.update_progress(100.0)
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.enqueue.return_value = job

        uc = AddOptimizationHistoryEntryUseCase(mock_queue)
        result = uc.execute(
            movie_id="movie-1",
            status="completed",
            profile="high_quality",
            progress=100.0,
        )

        mock_queue.enqueue.assert_called_once()
        arg = mock_queue.enqueue.call_args[0][0]
        assert isinstance(arg, OptimizationJob)
        assert arg.movie_id == "movie-1"
        assert arg.status == "completed"
        assert arg.profile == "high_quality"
        assert arg.progress == 100.0
        assert result["status"] == "completed"
        assert result["progress"] == 100.0
        assert result["profile"] == "high_quality"

    def test_valores_por_defecto(self):
        from src.optimizer.application.use_cases.add_optimization_history_entry import (
            AddOptimizationHistoryEntryUseCase,
        )
        job = OptimizationJob(movie_id="movie-2")
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.enqueue.return_value = job

        uc = AddOptimizationHistoryEntryUseCase(mock_queue)
        result = uc.execute(movie_id="movie-2")

        arg = mock_queue.enqueue.call_args[0][0]
        assert arg.status == "queued"
        assert arg.profile == "balanced"
        assert arg.progress == 0.0

"""Tests unitarios para ListOptimizationHistoryUseCase (RED)."""
from uuid import uuid4
from unittest.mock import MagicMock

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue


def _job(status, progress=0.0, profile="balanced", movie_id="movie-1"):
    j = OptimizationJob(
        id=uuid4(), movie_id=movie_id, status=status, profile=profile
    )
    j.update_progress(progress)
    return j


class TestListOptimizationHistoryUseCase:
    def test_devuelve_historial_paginado_con_limit_offset(self):
        from src.optimizer.application.use_cases.list_optimization_history import (
            ListOptimizationHistoryUseCase,
        )
        jobs = [_job("completed", 100.0, movie_id=f"m{i}") for i in range(5)]
        mock_queue = MagicMock(spec=IOptimizationQueue)

        def fake_list(limit=None, offset=None):
            start = offset or 0
            end = start + limit if limit is not None else None
            return jobs[start:end]

        mock_queue.list_jobs.side_effect = fake_list

        uc = ListOptimizationHistoryUseCase(mock_queue)
        result = uc.execute(limit=2, offset=1)

        mock_queue.list_jobs.assert_called_once_with(limit=2, offset=1)
        assert len(result) == 2
        assert result[0]["id"] == str(jobs[1].id)
        assert result[1]["id"] == str(jobs[2].id)
        for r in result:
            assert "progress" in r and "status" in r

    def test_devuelve_todo_sin_limit_offset(self):
        from src.optimizer.application.use_cases.list_optimization_history import (
            ListOptimizationHistoryUseCase,
        )
        jobs = [_job("queued", 0.0) for _ in range(3)]
        mock_queue = MagicMock(spec=IOptimizationQueue)

        def fake_list(limit=None, offset=None):
            return jobs[(offset or 0):] if limit is None else jobs[(offset or 0):(offset or 0 + limit)]

        mock_queue.list_jobs.side_effect = fake_list

        uc = ListOptimizationHistoryUseCase(mock_queue)
        result = uc.execute()

        mock_queue.list_jobs.assert_called_once_with(limit=None, offset=None)
        assert len(result) == 3

    def test_devuelve_lista_vacia(self):
        from src.optimizer.application.use_cases.list_optimization_history import (
            ListOptimizationHistoryUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.list_jobs.return_value = []

        uc = ListOptimizationHistoryUseCase(mock_queue)
        assert uc.execute(limit=10, offset=0) == []

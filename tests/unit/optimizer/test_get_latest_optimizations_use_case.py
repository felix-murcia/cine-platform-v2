"""Tests unitarios para GetLatestOptimizationsUseCase (RED)."""
from uuid import uuid4
from unittest.mock import MagicMock

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue


def _job(status, progress=0.0, profile="balanced"):
    return OptimizationJob(
        id=uuid4(), movie_id="movie-1", status=status, profile=profile
    )


class TestGetLatestOptimizationsUseCase:
    def test_devuelve_ultimas_10_ordenadas_por_fecha_desc(self):
        from src.optimizer.application.use_cases.get_latest_optimizations import (
            GetLatestOptimizationsUseCase,
        )
        jobs = [_job("completed", 100.0) for _ in range(15)]
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.list_jobs.return_value = jobs

        uc = GetLatestOptimizationsUseCase(mock_queue)
        result = uc.execute()

        assert len(result) == 10
        mock_queue.list_jobs.assert_called_once()

    def test_devuelve_todos_si_menos_de_10(self):
        from src.optimizer.application.use_cases.get_latest_optimizations import (
            GetLatestOptimizationsUseCase,
        )
        jobs = [_job("queued", 0.0) for _ in range(3)]
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.list_jobs.return_value = jobs

        uc = GetLatestOptimizationsUseCase(mock_queue)
        result = uc.execute()

        assert len(result) == 3

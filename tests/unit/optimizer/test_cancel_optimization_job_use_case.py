"""Tests unitarios para CancelOptimizationJobUseCase (TDD: Red -> Green)."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IOptimizationQueue


class TestCancelOptimizationJobUseCase:
    def test_execute_cancela_job_activo(self):
        from src.optimizer.application.use_cases.cancel_optimization_job import (
            CancelOptimizationJobUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        j1 = MagicMock(); j1.id = "job-1"; j1.status = "queued"
        j2 = MagicMock(); j2.id = "job-2"; j2.status = "completed"
        mock_queue.list_jobs.return_value = [j1, j2]
        mock_queue.cancel_job.return_value = True

        uc = CancelOptimizationJobUseCase(mock_queue)
        result = uc.execute()

        assert result == "job-1"
        mock_queue.cancel_job.assert_called_once_with("job-1")

    def test_execute_sin_job_activo_retorna_none(self):
        from src.optimizer.application.use_cases.cancel_optimization_job import (
            CancelOptimizationJobUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        j1 = MagicMock(); j1.id = "job-1"; j1.status = "completed"
        mock_queue.list_jobs.return_value = [j1]

        uc = CancelOptimizationJobUseCase(mock_queue)
        result = uc.execute()

        assert result is None
        mock_queue.cancel_job.assert_not_called()

    def test_execute_cola_vacia_retorna_none(self):
        from src.optimizer.application.use_cases.cancel_optimization_job import (
            CancelOptimizationJobUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.list_jobs.return_value = []

        uc = CancelOptimizationJobUseCase(mock_queue)
        result = uc.execute()

        assert result is None

"""Tests unitarios para GetOptimizationJobStatusUseCase (RED)."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IOptimizationQueue


class TestGetOptimizationJobStatusUseCase:
    def test_devuelve_estado_y_progreso_del_job_existente(self):
        from src.optimizer.application.use_cases.get_optimization_job_status import (
            GetOptimizationJobStatusUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        job = MagicMock()
        job.id = "job-1"; job.status = "started"; job.progress = 60.0
        job.movie_id = "movie-1"; job.profile = "balanced"
        job.created_at = None; job.started_at = None; job.completed_at = None
        job.result_file_path = None; job.error_message = None
        mock_queue.get_status.return_value = job

        uc = GetOptimizationJobStatusUseCase(mock_queue)
        result = uc.execute("job-1")

        assert result is not None
        assert result["id"] == "job-1"
        assert result["status"] == "started"
        assert result["progress"] == 60.0
        mock_queue.get_status.assert_called_once_with("job-1")

    def test_retorna_none_si_job_no_existe(self):
        from src.optimizer.application.use_cases.get_optimization_job_status import (
            GetOptimizationJobStatusUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.get_status.return_value = None
        uc = GetOptimizationJobStatusUseCase(mock_queue)
        assert uc.execute("no-existe") is None

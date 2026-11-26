"""Tests unitarios para ResumeOptimizationJobUseCase."""
from unittest.mock import MagicMock

import pytest

from src.shared.exceptions import NotFoundException
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue


def _make_job(status: str = "cancelled") -> OptimizationJob:
    job = OptimizationJob(movie_id=None, status=status, profile="balanced")
    job.progress = 49.6
    job.api_process_id = "proceso-muerto"
    job.error_message = "fallo previo"
    job.result_file_path = "/media/movies/x/Old-optimized.mp4"
    return job


class TestResumeOptimizationJobUseCase:
    def _uc(self, queue, service=None):
        from src.optimizer.application.use_cases.resume_optimization_job import (
            ResumeOptimizationJobUseCase,
        )

        return ResumeOptimizationJobUseCase(queue, service or MagicMock())

    def test_reanuda_job_cancelado_y_limpia_estado_previo(self):
        job = _make_job("cancelled")
        queue = MagicMock(spec=IOptimizationQueue)
        queue.get_status.side_effect = [job, job]
        service = MagicMock()

        result = self._uc(queue, service).execute(str(job.id))

        service.start_optimization.assert_called_once_with(str(job.id))
        queue.update_job.assert_called_once()
        assert job.api_process_id is None
        assert job.progress == 0.0
        assert job.error_message is None
        assert job.result_file_path is None
        assert job.status == "queued"
        assert result["id"] == str(job.id)

    def test_job_inexistente_lanza_not_found(self):
        queue = MagicMock(spec=IOptimizationQueue)
        queue.get_status.return_value = None

        with pytest.raises(NotFoundException):
            self._uc(queue).execute("no-existe")

    def test_estado_no_reanudable_lanza_value_error(self):
        job = _make_job("running")
        queue = MagicMock(spec=IOptimizationQueue)
        queue.get_status.return_value = job

        with pytest.raises(ValueError):
            self._uc(queue).execute(str(job.id))

"""Tests unitarios para OptimizeFileUseCase (RED)."""
from unittest.mock import MagicMock

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IEncoderService, IOptimizationQueue


class TestOptimizeFileUseCase:
    def test_optimiza_archivo_y_marca_completado(self):
        from src.optimizer.application.use_cases.optimize_file import (
            OptimizeFileUseCase,
        )
        job = OptimizationJob(movie_id="movie-1", status="queued", profile="balanced")
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.enqueue.return_value = job
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.encode.return_value = {"ok": True, "output_path": "/tmp/out.mkv"}

        uc = OptimizeFileUseCase(mock_queue, mock_encoder)
        result = uc.execute("/tmp/in.mkv", "balanced")

        mock_encoder.encode.assert_called_once_with("/tmp/in.mkv", "/tmp/in.mkv.optimized", "balanced")
        assert job.status == "completed"
        assert result["status"] == "completed"
        assert result["id"] == str(job.id)
        assert mock_queue.update_job.call_count == 2  # start + complete

    def test_marca_error_si_encoder_devuelve_ko(self):
        from src.optimizer.application.use_cases.optimize_file import (
            OptimizeFileUseCase,
        )
        job = OptimizationJob(movie_id="movie-1", status="queued", profile="balanced")
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.enqueue.return_value = job
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.encode.return_value = {"ok": False, "error": "codec no soportado"}

        uc = OptimizeFileUseCase(mock_queue, mock_encoder)
        result = uc.execute("/tmp/in.mkv", "balanced")

        assert job.status == "failed"
        assert result["status"] == "failed"
        assert "codec no soportado" in result["error"]
        assert mock_queue.update_job.call_count == 2  # start + error

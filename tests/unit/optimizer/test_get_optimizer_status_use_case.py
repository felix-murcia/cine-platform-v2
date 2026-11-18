"""Tests unitarios para GetOptimizerStatusUseCase (TDD: Red -> Green)."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IEncoderService
from src.optimizer.domain.ports.out import IOptimizationQueue


class TestGetOptimizerStatusUseCase:
    def test_execute_encoder_sano_y_jobs_en_cola(self):
        from src.optimizer.application.use_cases.get_optimizer_status import (
            GetOptimizerStatusUseCase,
        )
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.check_health.return_value = True

        mock_queue = MagicMock(spec=IOptimizationQueue)
        j1 = MagicMock(); j1.status = "queued"
        j2 = MagicMock(); j2.status = "started"
        j3 = MagicMock(); j3.status = "completed"
        mock_queue.list_jobs.return_value = [j1, j2, j3]

        uc = GetOptimizerStatusUseCase(mock_queue, mock_encoder)
        result = uc.execute()

        assert result["active"] is True
        assert result["encoder_healthy"] is True
        assert result["queued_jobs"] == 2

    def test_execute_encoder_no_sano(self):
        from src.optimizer.application.use_cases.get_optimizer_status import (
            GetOptimizerStatusUseCase,
        )
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.check_health.return_value = False

        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.list_jobs.return_value = []

        uc = GetOptimizerStatusUseCase(mock_queue, mock_encoder)
        result = uc.execute()

        assert result["active"] is False
        assert result["encoder_healthy"] is False
        assert result["queued_jobs"] == 0

    def test_execute_sin_jobs_devuelve_cero(self):
        from src.optimizer.application.use_cases.get_optimizer_status import (
            GetOptimizerStatusUseCase,
        )
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.check_health.return_value = True
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.list_jobs.return_value = []

        uc = GetOptimizerStatusUseCase(mock_queue, mock_encoder)
        result = uc.execute()

        assert result["queued_jobs"] == 0

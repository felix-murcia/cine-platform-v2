"""Tests unitarios para GetGpuStatusUseCase (RED)."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IEncoderService


class TestGetGpuStatusUseCase:
    def test_devuelve_gpu_available_del_encoder(self):
        from src.optimizer.application.use_cases.get_gpu_status import (
            GetGpuStatusUseCase,
        )
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.gpu_available.return_value = True
        uc = GetGpuStatusUseCase(mock_encoder)
        result = uc.execute()
        assert result == {"gpu_available": True}
        mock_encoder.gpu_available.assert_called_once()

    def test_devuelve_falso_si_encoder_no_tiene_gpu(self):
        from src.optimizer.application.use_cases.get_gpu_status import (
            GetGpuStatusUseCase,
        )
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.gpu_available.return_value = False
        uc = GetGpuStatusUseCase(mock_encoder)
        assert uc.execute() == {"gpu_available": False}

"""Tests unitarios para EstimateOptimizationUseCase (TDD: Red -> Green)."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IEncoderService


class TestEstimateOptimizationUseCase:
    def test_execute_devuelve_tamaño_estimado(self):
        from src.optimizer.application.use_cases.estimate_optimization import (
            EstimateOptimizationUseCase,
        )
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.estimate_size.return_value = 1_234_567

        library = MagicMock()
        library.engine_input.side_effect = lambda path: path
        uc = EstimateOptimizationUseCase(mock_encoder, library)
        result = uc.execute(file_path="/tmp/video.mkv", profile="balanced")

        assert result == 1_234_567
        mock_encoder.estimate_size.assert_called_once_with("/tmp/video.mkv", "balanced")

    def test_execute_retorna_cero_si_encoder_falla(self):
        from src.optimizer.application.use_cases.estimate_optimization import (
            EstimateOptimizationUseCase,
        )
        mock_encoder = MagicMock(spec=IEncoderService)
        mock_encoder.estimate_size.side_effect = Exception("encoder caído")

        library = MagicMock()
        library.engine_input.side_effect = lambda path: path
        uc = EstimateOptimizationUseCase(mock_encoder, library)
        result = uc.execute(file_path="/tmp/video.mkv", profile="balanced")

        assert result == 0

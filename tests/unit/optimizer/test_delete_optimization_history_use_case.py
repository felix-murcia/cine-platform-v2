"""Tests unitarios para DeleteOptimizationHistoryUseCase (RED)."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IOptimizationQueue


class TestDeleteOptimizationHistoryUseCase:
    def test_elimina_entrada_existente_retorna_true(self):
        from src.optimizer.application.use_cases.delete_optimization_history import (
            DeleteOptimizationHistoryUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.delete.return_value = True

        uc = DeleteOptimizationHistoryUseCase(mock_queue)
        assert uc.execute("job-1") is True
        mock_queue.delete.assert_called_once_with("job-1")

    def test_elimina_entrada_inexistente_retorna_false(self):
        from src.optimizer.application.use_cases.delete_optimization_history import (
            DeleteOptimizationHistoryUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        mock_queue.delete.return_value = False

        uc = DeleteOptimizationHistoryUseCase(mock_queue)
        assert uc.execute("no-existe") is False
        mock_queue.delete.assert_called_once_with("no-existe")

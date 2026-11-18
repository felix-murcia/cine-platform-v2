"""Tests unitarios para DeleteOptimizationHistoryUseCase."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


class TestDeleteOptimizationHistoryUseCase:
    def test_elimina_entrada_existente_retorna_true(self):
        from src.optimizer.application.use_cases.delete_optimization_history import (
            DeleteOptimizationHistoryUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.delete.return_value = True

        assert DeleteOptimizationHistoryUseCase(repo).execute("h-1") is True
        repo.delete.assert_called_once_with("h-1")

    def test_elimina_entrada_inexistente_retorna_false(self):
        from src.optimizer.application.use_cases.delete_optimization_history import (
            DeleteOptimizationHistoryUseCase,
        )

        repo = MagicMock(spec=IOptimizationHistoryRepository)
        repo.delete.return_value = False

        assert DeleteOptimizationHistoryUseCase(repo).execute("no-existe") is False
        repo.delete.assert_called_once_with("no-existe")

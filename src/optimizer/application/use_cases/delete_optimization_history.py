"""Caso de uso: eliminar una entrada del historial de optimizaciones."""

from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


class DeleteOptimizationHistoryUseCase:
    """Elimina una entrada del historial por su id."""

    def __init__(self, repo: IOptimizationHistoryRepository):
        self._repo = repo

    def execute(self, entry_id: str) -> bool:
        return self._repo.delete(entry_id)

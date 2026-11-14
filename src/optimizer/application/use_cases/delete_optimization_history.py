"""Caso de uso: eliminar una entrada del historial de optimizaciones."""
from src.optimizer.domain.ports.out import IOptimizationQueue


class DeleteOptimizationHistoryUseCase:
    """Elimina una entrada del historial por su id."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(self, job_id: str) -> bool:
        return self._queue.delete(job_id)

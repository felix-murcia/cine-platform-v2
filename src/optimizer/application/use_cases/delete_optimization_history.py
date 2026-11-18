"""Caso de uso: eliminar una entrada del historial de optimizaciones."""
from src.optimizer.domain.ports.out import IOptimizationJobRepository


class DeleteOptimizationHistoryUseCase:
    """Elimina una entrada del historial por su id."""

    def __init__(self, repo: IOptimizationJobRepository):
        self._repo = repo

    def execute(self, job_id: str) -> bool:
        return self._repo.delete(job_id)

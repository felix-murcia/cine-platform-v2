"""Caso de uso: cancelar un trabajo de optimización."""

from src.optimizer.domain.ports.out import IOptimizationCanceller, IOptimizationQueue
from src.shared.exceptions import NotFoundException, ValidationException


class CancelOptimizationUseCase:
    def __init__(self, queue: IOptimizationQueue, canceller: IOptimizationCanceller):
        self._queue = queue
        self._canceller = canceller

    def execute(self, job_id: str) -> None:
        if self._canceller.cancel_optimization(job_id):
            return
        job = self._queue.get_status(job_id)
        if job is None:
            raise NotFoundException("OptimizationJob", job_id)
        raise ValidationException(
            f"No se puede cancelar un trabajo en estado '{job.status}'"
        )

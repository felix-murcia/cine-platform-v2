"""Caso de uso: reintentar un trabajo que no llegó a arrancar o falló."""

from collections.abc import Callable

from src.optimizer.application.use_cases.process_optimization_job import (
    ProcessOptimizationJobUseCase,
)
from src.optimizer.domain.models import STARTABLE_JOB_STATUSES
from src.optimizer.domain.ports.out import IOptimizationQueue, IOptimizationStarter
from src.shared.exceptions import NotFoundException


class RetryOptimizationJobUseCase:
    def __init__(
        self,
        queue: IOptimizationQueue,
        optimizer: Callable[[], IOptimizationStarter],
    ):
        self._queue = queue
        self._optimizer = optimizer

    def execute(self, job_id: str) -> dict:
        job = self._queue.get_status(job_id)
        if job is None:
            raise NotFoundException("OptimizationJob", job_id)
        if job.status not in STARTABLE_JOB_STATUSES:
            return {
                "status": job.status,
                "message": "El trabajo no está en estado reintenable",
            }
        ProcessOptimizationJobUseCase(self._queue, self._optimizer()).execute(job_id)
        job = self._queue.get_status(job_id) or job
        return {
            "id": str(job.id),
            "status": job.status,
            "message": "Reintento de optimización iniciado.",
        }

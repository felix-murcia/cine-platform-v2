"""Coordinación entre los hilos que comparten un trabajo de optimización."""

import threading

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue

# Estados en los que el trabajo tiene un proceso en marcha
IN_PROGRESS_STATUSES = ("started", "running")


class JobGuard:
    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue
        # lock: lectura-modificación-escritura de un trabajo.
        # start_lock: un solo arranque a la vez.
        self.lock = threading.Lock()
        self.start_lock = threading.Lock()
        # Trabajos cuyo resultado se está moviendo: ya no admiten cancelación.
        self.finalizing: set[str] = set()

    def in_progress(self, job_id: str) -> OptimizationJob | None:
        job = self._queue.get_status(job_id)
        return job if job and job.status in IN_PROGRESS_STATUSES else None

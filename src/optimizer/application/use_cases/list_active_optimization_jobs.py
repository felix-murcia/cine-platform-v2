"""Caso de uso: listar los trabajos de optimización activos (queued/started/running)."""

from src.optimizer.domain.models import ACTIVE_JOB_STATUSES
from src.optimizer.domain.ports.out import IOptimizationQueue


class ListActiveOptimizationJobsUseCase:
    """Devuelve solo los trabajos cuya ejecución está en curso."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(self):
        jobs = self._queue.list_jobs() or []
        return [
            {
                "id": str(j.id),
                "status": j.status,
                "progress": j.progress,
                "profile": j.profile,
                "movie_id": str(j.movie_id),
            }
            for j in jobs
            if j.status in ACTIVE_JOB_STATUSES
        ]

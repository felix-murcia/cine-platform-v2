"""Caso de uso: cancelar el trabajo de optimización activo."""

from src.optimizer.domain.ports.out import IOptimizationQueue


class CancelOptimizationJobUseCase:
    """Cancela el primer trabajo de optimización en estado activo (queued/started/running)."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(self):
        """Devuelve el id del trabajo cancelado, o None si no hay trabajo activo."""
        jobs = self._queue.list_jobs() or []
        active_statuses = {"queued", "started", "running"}
        for job in jobs:
            if job.status in active_statuses:
                canceled = self._queue.cancel_job(str(job.id))
                if canceled:
                    return str(job.id)
                break
        return None

"""Caso de uso: obtener el estado actual del optimizador."""

from src.optimizer.domain.models import ACTIVE_JOB_STATUSES
from src.optimizer.domain.ports.out import IEncoderService, IOptimizationQueue


class GetOptimizerStatusUseCase:
    """Indica si el optimizador está activo y cuántos trabajos hay en cola."""

    def __init__(self, queue: IOptimizationQueue, encoder_service: IEncoderService):
        self._queue = queue
        self._encoder = encoder_service

    def execute(self) -> dict:
        """Devuelve {active, encoder_healthy, queued_jobs}."""
        encoder_healthy = bool(self._encoder.check_health())
        jobs = self._queue.list_jobs() or []
        queued_jobs = sum(1 for j in jobs if j.status in ACTIVE_JOB_STATUSES)
        return {
            "active": encoder_healthy,
            "encoder_healthy": encoder_healthy,
            "queued_jobs": queued_jobs,
        }

"""Caso de uso: reanudar un trabajo de optimización cancelado o fallido."""

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue, IOptimizationStarter
from src.shared.exceptions import NotFoundException, ValidationException

RESUMABLE_STATUSES = frozenset({"queued", "cancelled", "failed"})


class ResumeOptimizationJobUseCase:
    """Reanuda un trabajo existente conservando sus datos (input, output, profile).

    Limpia el estado de la ejecución anterior (api_process_id, progreso, error)
    y relanza el procesamiento asíncrono con el mismo trabajo.
    """

    def __init__(
        self,
        queue: IOptimizationQueue,
        optimizer_service: IOptimizationStarter,
    ):
        self._queue = queue
        self._optimizer_service = optimizer_service

    def execute(self, job_id: str) -> dict:
        job = self._queue.get_status(job_id)
        if job is None:
            raise NotFoundException("OptimizationJob", job_id)
        restart = self._optimizer_service.restart_optimization
        if not restart(job_id, RESUMABLE_STATUSES):
            raise ValidationException(
                f"No se puede reanudar un trabajo en estado '{job.status}'"
            )

        resumed = self._queue.get_status(job_id) or job
        return _to_dict(resumed)


def _to_dict(job: OptimizationJob) -> dict:
    return {
        "id": str(job.id),
        "status": job.status,
        "progress": job.progress,
        "profile": job.profile,
        "message": (
            f"No se pudo reanudar: {job.error_message}"
            if job.status == "failed"
            else "Optimización reanudada."
        ),
    }

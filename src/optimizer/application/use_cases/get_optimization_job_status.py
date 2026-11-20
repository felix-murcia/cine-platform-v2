"""Caso de uso: obtener estado y progreso de un trabajo de optimización."""

from src.optimizer.domain.ports.out import IOptimizationQueue


class GetOptimizationJobStatusUseCase:
    """Devuelve el estado y progreso de un trabajo, o None si no existe."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(self, job_id: str):
        job = self._queue.get_status(job_id)
        if job is None:
            return None
        return {
            "id": str(job.id),
            "status": job.status,
            "progress": job.progress,
            "movie_id": str(job.movie_id),
            "profile": job.profile,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "result_file_path": job.result_file_path,
            "error_message": job.error_message,
        }

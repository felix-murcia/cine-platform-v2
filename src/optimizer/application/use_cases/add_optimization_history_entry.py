"""Caso de uso: añadir una entrada al historial de optimizaciones."""
from uuid import uuid4

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue


class AddOptimizationHistoryEntryUseCase:
    """Añade una entrada al historial (útil para migración de datos legacy o tests)."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(
        self,
        movie_id: str,
        status: str = "queued",
        profile: str = "balanced",
        result_file_path: str | None = None,
        error_message: str | None = None,
        progress: float = 0.0,
    ) -> dict:
        job = OptimizationJob(
            id=uuid4(),
            movie_id=movie_id,
            status=status or "queued",
            profile=profile or "balanced",
            result_file_path=result_file_path,
            error_message=error_message,
        )
        job.update_progress(progress)
        saved = self._queue.enqueue(job)
        return {
            "id": str(saved.id),
            "movie_id": str(saved.movie_id),
            "status": saved.status,
            "profile": saved.profile,
            "progress": saved.progress,
            "created_at": saved.created_at.isoformat() if saved.created_at else None,
            "started_at": saved.started_at.isoformat() if saved.started_at else None,
            "completed_at": saved.completed_at.isoformat() if saved.completed_at else None,
            "result_file_path": saved.result_file_path,
            "error_message": saved.error_message,
        }

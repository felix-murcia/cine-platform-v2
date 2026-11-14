"""Caso de uso: listar historial de optimizaciones paginado."""
from typing import Optional

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue


class ListOptimizationHistoryUseCase:
    """Devuelve el historial de optimizaciones paginado (limit/offset)."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(
        self, limit: Optional[int] = None, offset: Optional[int] = None
    ):
        jobs = self._queue.list_jobs(limit=limit, offset=offset)
        return [self._to_dict(j) for j in jobs]

    @staticmethod
    def _to_dict(j: OptimizationJob) -> dict:
        return {
            "id": str(j.id),
            "movie_id": str(j.movie_id),
            "status": j.status,
            "profile": j.profile,
            "progress": j.progress,
            "created_at": j.created_at.isoformat() if j.created_at else None,
            "started_at": j.started_at.isoformat() if j.started_at else None,
            "completed_at": j.completed_at.isoformat() if j.completed_at else None,
            "result_file_path": j.result_file_path,
            "error_message": j.error_message,
        }

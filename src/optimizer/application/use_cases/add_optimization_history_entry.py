"""Caso de uso: añadir una entrada al historial de optimizaciones."""

import uuid
from datetime import UTC, datetime

from src.optimizer.domain.models import OptimizationHistoryEntry
from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


class AddOptimizationHistoryEntryUseCase:
    """Añade una entrada al historial (migración de datos legacy o tests)."""

    def __init__(self, repo: IOptimizationHistoryRepository):
        self._repo = repo

    def execute(
        self,
        movie_id: str,
        status: str = "completed",
        profile: str = "balanced",
        result_file_path: str | None = None,
        error_message: str | None = None,
        progress: float = 0.0,
    ) -> dict:
        now = datetime.now(UTC)
        entry = OptimizationHistoryEntry(
            id=str(uuid.uuid4()),
            job_id=str(uuid.uuid4()),
            status=status or "completed",
            created_at=now,
            torrent_name=movie_id,
            movie_name=movie_id,
            output_file=result_file_path,
            profile=profile or "balanced",
            optimization_end=now
            if status in {"completed", "failed", "error"}
            else None,
            error_message=error_message,
        )
        saved = self._repo.add(entry)
        return saved.to_dict()

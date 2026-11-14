"""Caso de uso: obtener las últimas 10 optimizaciones."""
from datetime import datetime
from typing import List

from src.optimizer.application.use_cases.list_optimization_history import (
    ListOptimizationHistoryUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue


class GetLatestOptimizationsUseCase:
    """Devuelve las últimas 10 optimizaciones ordenadas por fecha descendente."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(self) -> List[dict]:
        jobs = self._queue.list_jobs() or []
        ordered = sorted(
            jobs,
            key=lambda j: j.created_at or datetime.min,
            reverse=True,
        )
        return [ListOptimizationHistoryUseCase._to_dict(j) for j in ordered[:10]]

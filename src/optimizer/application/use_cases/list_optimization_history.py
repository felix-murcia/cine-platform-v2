"""Caso de uso: listar historial de optimizaciones."""
from typing import List, Optional

from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


class ListOptimizationHistoryUseCase:
    """Devuelve el historial persistente paginado (limit/offset)."""

    def __init__(self, repo: IOptimizationHistoryRepository):
        self._repo = repo

    def execute(
        self, limit: Optional[int] = None, offset: Optional[int] = None
    ) -> List[dict]:
        entries = self._repo.list_entries(limit=limit, offset=offset)
        return [entry.to_dict() for entry in entries]

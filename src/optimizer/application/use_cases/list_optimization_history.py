"""Caso de uso: listar historial de optimizaciones."""

from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


class ListOptimizationHistoryUseCase:
    """Devuelve el historial persistente paginado (limit/offset)."""

    def __init__(self, repo: IOptimizationHistoryRepository):
        self._repo = repo

    def execute(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[dict]:
        entries = self._repo.list_entries(limit=limit, offset=offset)
        return [entry.to_dict() for entry in entries]

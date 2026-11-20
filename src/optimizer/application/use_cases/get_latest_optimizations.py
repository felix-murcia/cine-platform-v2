"""Caso de uso: obtener las últimas optimizaciones del historial."""

from src.optimizer.domain.ports.out import IOptimizationHistoryRepository


class GetLatestOptimizationsUseCase:
    """Devuelve las últimas 10 entradas del historial."""

    def __init__(self, repo: IOptimizationHistoryRepository):
        self._repo = repo

    def execute(self) -> list[dict]:
        entries = self._repo.list_entries(limit=10, offset=0)
        return [entry.to_dict() for entry in entries]

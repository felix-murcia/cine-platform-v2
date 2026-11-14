"""Caso de uso US-053: Búsqueda paralela en Prowlarr y Jackett."""
import asyncio
from typing import List

from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService


class ParallelSearchUseCase:
    """Busca en Prowlarr y Jackett en paralelo, unifica y ordena por seeders."""

    def __init__(self, prowlarr: IIndexerService, jackett: IIndexerService):
        self._prowlarr = prowlarr
        self._jackett = jackett

    def execute(self, query: str, limit: int = 20) -> List[SearchResult]:
        """Busca en ambos indexadores en paralelo y devuelve resultados unificados.

        Los resultados se ordenan por seeders (descendente) y se limita a `limit`.
        """
        query = (query or "").strip()
        if not query:
            raise ValueError("query no puede estar vacía")

        async def _gather():
            return await asyncio.gather(
                asyncio.to_thread(self._prowlarr.search, query=query, limit=limit),
                asyncio.to_thread(self._jackett.search, query=query, limit=limit),
            )

        prowlarr_results, jackett_results = asyncio.run(_gather())
        merged: List[SearchResult] = prowlarr_results + jackett_results
        merged.sort(key=lambda r: r.seeders, reverse=True)
        return merged[:limit]

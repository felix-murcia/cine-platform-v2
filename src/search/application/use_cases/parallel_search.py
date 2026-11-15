"""Caso de uso US-053: Búsqueda paralela en Prowlarr y Jackett."""
import asyncio
from typing import List

from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService


class ParallelSearchUseCase:
    """Busca en Prowlarr y Jackett en paralelo, unifica y ordena por seeders.

    Cada indexador puede habilitarse o deshabilitarse mediante los flags
    `prowlarr_enabled` y `jackett_enabled` (por defecto True).
    """

    def __init__(
        self,
        prowlarr: IIndexerService,
        jackett: IIndexerService,
        prowlarr_enabled: bool = True,
        jackett_enabled: bool = True,
    ):
        self._prowlarr = prowlarr
        self._jackett = jackett
        self._prowlarr_enabled = prowlarr_enabled
        self._jackett_enabled = jackett_enabled

    def execute(self, query: str, limit: int = 20) -> List[SearchResult]:
        """Busca en los indexadores habilitados en paralelo y devuelve resultados unificados.

        Los resultados se ordenan por seeders (descendente) y se limita a `limit`.
        """
        query = (query or "").strip()
        if not query:
            raise ValueError("query no puede estar vacía")

        calls = []
        if self._prowlarr_enabled:
            calls.append(
                asyncio.to_thread(self._prowlarr.search, query=query, limit=limit)
            )
        if self._jackett_enabled:
            calls.append(
                asyncio.to_thread(self._jackett.search, query=query, limit=limit)
            )

        async def _gather():
            return await asyncio.gather(*calls) if calls else []

        results_per_indexer = asyncio.run(_gather())

        merged: List[SearchResult] = []
        for results in results_per_indexer:
            merged.extend(results)
        merged.sort(key=lambda r: r.seeders, reverse=True)
        return merged[:limit]

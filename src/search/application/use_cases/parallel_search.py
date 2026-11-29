"""Caso de uso US-053: Búsqueda paralela en Prowlarr y Jackett."""

import asyncio

from src.search.domain.errors import IndexerUnavailableError
from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService
from src.shared.exceptions import ValidationException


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

    def execute(self, query: str, limit: int = 20) -> list[SearchResult]:
        """Busca en los indexadores habilitados en paralelo y devuelve resultados unificados.

        Se descartan los resultados sin seeders; el resto se ordena por seeders
        (descendente) y se limita a `limit`.
        Si un indexador falla, se conservan los resultados del resto. Solo si
        fallan todos se propaga `IndexerUnavailableError`.
        """
        query = (query or "").strip()
        if not query:
            raise ValidationException("query no puede estar vacía")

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
            return await asyncio.gather(*calls, return_exceptions=True) if calls else []

        resultados = asyncio.run(_gather())

        merged: list[SearchResult] = []
        fallos: list[BaseException] = []
        for resultado in resultados:
            if isinstance(resultado, BaseException):
                fallos.append(resultado)
            else:
                merged.extend(resultado)

        if fallos and len(fallos) == len(resultados):
            raise IndexerUnavailableError(
                "Ningún indexador disponible: "
                + "; ".join(str(fallo) for fallo in fallos)
            )

        # Sin seeders el torrent está muerto: no se ofrece.
        merged = [r for r in merged if (r.seeders or 0) > 0]
        merged.sort(key=lambda r: r.seeders, reverse=True)
        return merged[:limit]

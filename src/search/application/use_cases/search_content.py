"""Caso de uso US-050: Buscar contenido en indexadores de torrents."""
from typing import List

from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService


class SearchContentUseCase:
    """Busca contenido en un indexador de torrents (Prowlarr o Jackett)."""

    def __init__(self, indexer: IIndexerService):
        self._indexer = indexer

    def execute(self, query: str, limit: int = 20) -> List[SearchResult]:
        """
        Busca contenido por término.

        Args:
            query: Término de búsqueda.
            limit: Número máximo de resultados.

        Returns:
            Lista de resultados normalizados.

        Raises:
            ValueError: si la consulta está vacía.
        """
        query = (query or "").strip()
        if not query:
            raise ValueError("query no puede estar vacía")
        return self._indexer.search(query=query, limit=limit)

    def health(self) -> bool:
        """Verifica si el indexador está disponible."""
        return self._indexer.health()

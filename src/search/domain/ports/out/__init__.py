"""Puerto de salida - Servicio de indexación de torrents (Prowlarr / Jackett)."""
from typing import List

from src.search.domain.models import SearchResult


class IIndexerService:
    """Puerto para buscar contenido en indexadores de torrents.

    Dependencias apuntan al dominio: este puerto no conoce ni Prowlarr ni Jackett.
    """

    def search(self, query: str, limit: int = 20) -> List[SearchResult]:
        """Busca contenido por término y devuelve resultados normalizados."""
        ...

    def health(self) -> bool:
        """Verifica si el indexador está disponible."""
        ...

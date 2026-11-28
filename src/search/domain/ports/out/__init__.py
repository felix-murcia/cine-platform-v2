"""Puerto de salida - Servicio de indexación de torrents (Prowlarr / Jackett)."""

from abc import ABC, abstractmethod

from src.search.domain.models import SearchResult


class IIndexerService(ABC):
    """Puerto para buscar contenido en indexadores de torrents.

    Dependencias apuntan al dominio: este puerto no conoce ni Prowlarr ni Jackett.
    """

    @abstractmethod
    def search(self, query: str, limit: int = 20) -> list[SearchResult]:
        """Busca contenido por término y devuelve resultados normalizados."""

    @abstractmethod
    def health(self) -> bool:
        """Verifica si el indexador está disponible."""


class ICatalogSearch(ABC):
    @abstractmethod
    def search(self, query: str, limit: int, offset: int) -> list[dict]:
        """Películas y series que coinciden, como resultados de búsqueda."""

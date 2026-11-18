"""Puerto de salida para caché de catálogo."""
from typing import Any, Optional, Protocol


class ICatalogCache(Protocol):
    """Interfaz para caché de catálogo (hexagonal)."""

    def get_movies_list(self, limit: int, offset: int) -> Optional[Any]:
        ...

    def set_movies_list(self, limit: int, offset: int, data: Any, ttl: Optional[int] = None) -> None:
        ...

    def get_movies_recent(self, limit: int) -> Optional[Any]:
        ...

    def set_movies_recent(self, limit: int, data: Any, ttl: Optional[int] = None) -> None:
        ...

    def get_movies_by_genre(self) -> Optional[Any]:
        ...

    def set_movies_by_genre(self, data: Any, ttl: Optional[int] = None) -> None:
        ...

    def get_series_by_genre(self) -> Optional[Any]:
        ...

    def set_series_by_genre(self, data: Any, ttl: Optional[int] = None) -> None:
        ...

    def invalidate_all(self) -> None:
        ...

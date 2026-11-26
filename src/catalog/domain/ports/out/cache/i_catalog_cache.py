"""Puerto de salida para caché de catálogo."""

from typing import Any, Protocol


class ICatalogCache(Protocol):
    """Interfaz para caché de catálogo (hexagonal)."""

    def get_movies_list(
        self, limit: int, offset: int, sort: str, dir: str
    ) -> Any | None: ...

    def set_movies_list(
        self,
        limit: int,
        offset: int,
        sort: str,
        dir: str,
        data: Any,
        ttl: int | None = None,
    ) -> None: ...

    def get_movies_recent(self, limit: int) -> Any | None: ...

    def set_movies_recent(
        self, limit: int, data: Any, ttl: int | None = None
    ) -> None: ...

    def get_movies_by_genre(self) -> Any | None: ...

    def set_movies_by_genre(self, data: Any, ttl: int | None = None) -> None: ...

    def get_series_by_genre(self) -> Any | None: ...

    def set_series_by_genre(self, data: Any, ttl: int | None = None) -> None: ...

    def invalidate_all(self) -> None: ...

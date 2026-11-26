"""Puertos de salida - Repositorios de watchlist"""

from src.shared.kernel import MediaType
from src.watchlist.domain.models import Favorite, WatchHistory, WatchlistItem


class IWatchHistoryRepository:
    """Puerto para persistencia del historial de visualización."""

    def find_by_user(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[WatchHistory]:
        """Del más reciente al más antiguo."""

    def save(self, history: WatchHistory) -> WatchHistory: ...


class IFavoriteRepository:
    """Puerto para persistencia de favoritos."""

    def find_by_user(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[Favorite]:
        """Del más reciente al más antiguo."""

    def is_favorite(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> bool: ...

    def save(self, favorite: Favorite) -> Favorite: ...

    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> bool: ...


class IWatchlistRepository:
    """Puerto para persistencia de watchlist (guardar para ver después)."""

    def find_by_user(self, user_id: str) -> list[WatchlistItem]: ...

    def is_in_watchlist(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> bool: ...

    def save(self, item: WatchlistItem) -> WatchlistItem: ...

    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> bool: ...

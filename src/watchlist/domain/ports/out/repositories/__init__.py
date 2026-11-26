"""Puertos de salida - Repositorios de watchlist"""

from abc import ABC, abstractmethod

from src.shared.kernel import MediaType
from src.watchlist.domain.models import Favorite, WatchHistory, WatchlistItem


class IWatchHistoryRepository(ABC):
    """Puerto para persistencia del historial de visualización."""

    @abstractmethod
    def find_by_user(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[WatchHistory]:
        """Del más reciente al más antiguo."""

    @abstractmethod
    def save(self, history: WatchHistory) -> WatchHistory: ...


class IFavoriteRepository(ABC):
    """Puerto para persistencia de favoritos."""

    @abstractmethod
    def find_by_user(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[Favorite]:
        """Del más reciente al más antiguo."""

    @abstractmethod
    def is_favorite(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> bool: ...

    @abstractmethod
    def save(self, favorite: Favorite) -> Favorite: ...

    @abstractmethod
    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> bool: ...


class IWatchlistRepository(ABC):
    """Puerto para persistencia de watchlist (guardar para ver después)."""

    @abstractmethod
    def find_by_user(self, user_id: str) -> list[WatchlistItem]: ...

    @abstractmethod
    def is_in_watchlist(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> bool: ...

    @abstractmethod
    def save(self, item: WatchlistItem) -> WatchlistItem: ...

    @abstractmethod
    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> bool: ...

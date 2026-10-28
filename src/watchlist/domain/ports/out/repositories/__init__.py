"""Puertos de salida - Repositorios de watchlist"""
from typing import List, Optional

from src.watchlist.domain.models import Favorite, WatchHistory
from src.shared.kernel import MediaType


class IWatchHistoryRepository:
    """Puerto para persistencia del historial de visualización."""

    def find_by_user(self, user_id: str) -> List[WatchHistory]: ...

    def save(self, history: WatchHistory) -> WatchHistory: ...


class IFavoriteRepository:
    """Puerto para persistencia de favoritos."""

    def find_by_user(self, user_id: str) -> List[Favorite]: ...

    def is_favorite(self, user_id: str, media_type: MediaType, media_id: str) -> bool: ...

    def save(self, favorite: Favorite) -> Favorite: ...

    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> bool: ...
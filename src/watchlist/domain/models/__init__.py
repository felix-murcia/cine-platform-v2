"""Modelos del dominio de watchlist"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID

from src.shared.kernel import MediaType

__all__ = [
    "Favorite",
    "MediaType",
    "WatchHistory",
    "WatchlistItem",
]


@dataclass
class WatchHistory:
    """Registro de contenido visto"""

    id: UUID | None = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    watch_date: datetime = datetime.now()
    duration_watched: int = 0


@dataclass
class Favorite:
    """Contenido marcado como favorito"""

    id: UUID | None = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    created_at: datetime = datetime.now()


@dataclass
class WatchlistItem:
    """Contenido marcado para ver después (watchlist), separado de favoritos."""

    id: UUID | None = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    created_at: datetime = datetime.now()

"""Modelos del dominio del reproductor"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID

from src.shared.kernel import MediaType


__all__ = [
    "MediaType",
    "Progress",
    "WatchHistory",
    "Favorite",
]


@dataclass
class Progress:
    """Entidad que representa el progreso de reproducción"""

    id: Optional[UUID] = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    position: int = 0
    duration: int = 0
    is_completed: bool = False
    watch_count: int = 0
    last_watched: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def percentage(self) -> float:
        if self.duration > 0:
            return min((self.position / self.duration) * 100, 100)
        return 0

    def remaining_time(self) -> int:
        return max(self.duration - self.position, 0)

    def mark_completed(self):
        self.is_completed = True
        self.position = self.duration
        self.updated_at = datetime.now()

    def update_position(self, new_position: int):
        self.position = new_position
        self.last_watched = datetime.now()
        self.updated_at = datetime.now()
        if self.duration > 0 and self.position >= self.duration * 0.9:
            self.is_completed = True


@dataclass
class WatchHistory:
    """Registro de contenido visto"""

    id: Optional[UUID] = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    watch_date: datetime = field(default_factory=datetime.now)
    duration_watched: int = 0


@dataclass
class Favorite:
    """Contenido marcado como favorito"""

    id: Optional[UUID] = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    created_at: datetime = field(default_factory=datetime.now)
"""Modelos del dominio del reproductor"""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from src.shared.kernel import MediaType
from src.shared.kernel.clock import utcnow

__all__ = [
    "Favorite",
    "MediaType",
    "Progress",
    "WatchHistory",
]


# Por debajo no se considera empezada (como en el legacy).
MIN_RESUME_SECONDS = 30


@dataclass
class Progress:
    """Entidad que representa el progreso de reproducción"""

    id: UUID | None = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    position: int = 0
    duration: int = 0
    is_completed: bool = False
    watch_count: int = 0
    last_watched: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def percentage(self) -> float:
        if self.duration > 0:
            return min((self.position / self.duration) * 100, 100)
        return 0

    def is_resumable(self) -> bool:
        return (
            not self.is_completed
            and self.duration > 0
            and self.position >= MIN_RESUME_SECONDS
        )

    def mark_completed(self):
        self.is_completed = True
        self.position = self.duration
        self.updated_at = utcnow()

    def update_position(self, new_position: int):
        self.position = new_position
        self.last_watched = utcnow()
        self.updated_at = utcnow()
        if self.duration > 0 and self.position >= self.duration * 0.9:
            self.is_completed = True


@dataclass
class WatchHistory:
    """Registro de contenido visto"""

    id: UUID | None = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    watch_date: datetime = field(default_factory=utcnow)
    duration_watched: int = 0


@dataclass
class Favorite:
    """Contenido marcado como favorito"""

    id: UUID | None = None
    user_id: UUID = UUID(int=0)
    media_type: MediaType = MediaType.MOVIE
    media_id: UUID = UUID(int=0)
    created_at: datetime = field(default_factory=utcnow)

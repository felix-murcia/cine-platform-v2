"""DTOs del reproductor"""
from dataclasses import dataclass
from typing import Optional

from src.catalog.domain.models import Movie
from src.player.domain.models import Progress


@dataclass(frozen=True)
class StreamSource:
    """Fuente de reproducción resuelta para una película."""

    movie: Movie
    stream_path: str
    file_size: int
    progress: Optional[Progress] = None
"""Puertos de salida - Repositorios del reproductor"""
from typing import List, Optional, Set

from src.player.domain.models import Progress
from src.shared.kernel import MediaType


class IProgressRepository:
    """Puerto para persistencia del progreso de reproducción."""

    def get_by_user_and_media(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> Optional[Progress]: ...

    def find_by_user(self, user_id: str) -> List[Progress]: ...

    def find_in_progress(self, user_id: str) -> List[Progress]: ...

    def get_watched_movie_ids(self, user_id: str) -> Set[str]: ...

    def get_watched_serie_ids(self, user_id: str) -> Set[str]: ...

    def save(self, progress: Progress) -> Progress: ...

    def mark_completed(self, progress: Progress) -> Progress: ...


class IProgressWriter:
    """Puerto para escritura de progreso de reproducción."""

    def save(self, progress: Progress) -> Progress: ...

    def mark_completed(self, progress: Progress) -> Progress: ...
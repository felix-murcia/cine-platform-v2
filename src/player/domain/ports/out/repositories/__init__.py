"""Puertos de salida - Repositorios del reproductor"""

from abc import ABC, abstractmethod

from src.player.domain.models import Progress
from src.shared.kernel import MediaType


class IProgressRepository(ABC):
    """Puerto para persistencia del progreso de reproducción."""

    @abstractmethod
    def get_by_user_and_media(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> Progress | None: ...

    @abstractmethod
    def find_by_user(self, user_id: str) -> list[Progress]: ...

    @abstractmethod
    def find_in_progress(self, user_id: str) -> list[Progress]: ...

    @abstractmethod
    def get_watched_movie_ids(self, user_id: str) -> set[str]: ...

    @abstractmethod
    def get_movie_progress_percents(self, user_id: str) -> dict[str, int]: ...

    @abstractmethod
    def get_watched_serie_ids(self, user_id: str) -> set[str]: ...

    @abstractmethod
    def save(self, progress: Progress) -> Progress: ...

    @abstractmethod
    def mark_completed(self, progress: Progress) -> Progress: ...

    @abstractmethod
    def delete(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> None: ...


class IProgressWriter(ABC):
    """Puerto para escritura de progreso de reproducción."""

    @abstractmethod
    def save(self, progress: Progress) -> Progress: ...

    @abstractmethod
    def mark_completed(self, progress: Progress) -> Progress: ...

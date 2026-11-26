"""Lo que el reproductor necesita de la unidad de trabajo."""

from typing import Protocol


class PlayableMedia(Protocol):
    path: str


class MovieLookup(Protocol):
    def get_by_id(self, movie_id: str) -> PlayableMedia | None: ...


class EpisodeLookup(Protocol):
    def get_episode_by_id(self, episode_id: str) -> PlayableMedia | None: ...


class MediaUnitOfWork(Protocol):
    @property
    def movies(self) -> MovieLookup: ...

    @property
    def series(self) -> EpisodeLookup: ...

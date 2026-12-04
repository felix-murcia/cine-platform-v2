"""Lo que el reproductor necesita de la unidad de trabajo."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from src.player.domain.ports.out.repositories import IProgressRepository


class PlayableMedia(Protocol):
    path: str


class MovieLookup(Protocol):
    def get_by_id(self, movie_id: str) -> PlayableMedia | None: ...


class EpisodeLookup(Protocol):
    def get_episode_by_id(self, episode_id: str) -> PlayableMedia | None: ...


class StoredMovie(Protocol):
    id: UUID | None
    path: str


class MovieListing(Protocol):
    def list_all(self) -> Sequence[StoredMovie]: ...


class MediaUnitOfWork(Protocol):
    @property
    def movies(self) -> MovieLookup: ...

    @property
    def series(self) -> EpisodeLookup: ...


class MovieCard(Protocol):
    title: str

    @property
    def has_poster(self) -> bool: ...


class EpisodeCard(Protocol):
    title: str
    serie_id: UUID | None


class SerieCard(Protocol):
    name: str
    has_poster: bool


class MovieCards(Protocol):
    def get_by_id(self, movie_id: str) -> MovieCard | None: ...


class EpisodeCards(Protocol):
    def get_episode_by_id(self, episode_id: str) -> EpisodeCard | None: ...

    def get_by_id(self, serie_id: str) -> SerieCard | None: ...


class CardUnitOfWork(Protocol):
    """Datos de presentación del medio que se va a reproducir."""

    @property
    def movies(self) -> MovieCards: ...

    @property
    def series(self) -> EpisodeCards: ...

    @property
    def progress(self) -> IProgressRepository: ...


class ProgressUnitOfWork(Protocol):
    @property
    def progress(self) -> IProgressRepository: ...

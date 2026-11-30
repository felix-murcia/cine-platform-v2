"""Lo que el catálogo necesita de la unidad de trabajo."""

from typing import Protocol

from src.catalog.domain.ports.out.repositories import (
    IMovieRepository,
    ISerieRepository,
)


class WatchedContent(Protocol):
    def get_watched_movie_ids(self, user_id: str) -> set[str]: ...

    def get_movie_progress_percents(self, user_id: str) -> dict[str, int]: ...

    def get_watched_serie_ids(self, user_id: str) -> set[str]: ...


class CatalogUnitOfWork(Protocol):
    @property
    def movies(self) -> IMovieRepository: ...

    @property
    def series(self) -> ISerieRepository: ...

    @property
    def progress(self) -> WatchedContent: ...

    def commit(self) -> None: ...

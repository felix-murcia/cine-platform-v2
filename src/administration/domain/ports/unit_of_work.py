"""Lo que la administración necesita de la unidad de trabajo."""

from typing import Protocol


class CatalogLookup(Protocol):
    def get_by_id(self, movie_id: str) -> object | None: ...


class AdminUnitOfWork(Protocol):
    @property
    def movies(self) -> CatalogLookup: ...

    def commit(self) -> None: ...

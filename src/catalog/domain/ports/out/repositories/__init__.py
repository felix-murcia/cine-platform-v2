"""Puertos de salida - Repositorios para catálogo"""

from typing import TYPE_CHECKING, Optional

from src.catalog.domain.models import (
    CatalogEntryRef,
    Episode,
    Movie,
    PosterImage,
    Serie,
)

if TYPE_CHECKING:
    from src.catalog.domain.filters import MovieFilter


class IMovieReader:
    """Puerto para lectura de películas"""

    def list_paginated(
        self, limit: int, offset: int, sort: str = "created_at", dir: str = "desc"
    ) -> tuple[list[Movie], int]: ...

    def list_filtered(
        self, filters: "MovieFilter", limit: int, offset: int
    ) -> tuple[list[Movie], int]: ...

    def search_paginated(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Movie], int]: ...

    def get_by_genre(self, genre: str) -> list[Movie]: ...

    def get_by_year(self, year: int) -> list[Movie]: ...

    def get_optimized(self) -> list[Movie]: ...

    def find_by_filename(self, filename: str) -> Movie | None: ...

    def find_by_title_and_year(self, title: str, year: int | None) -> list[Movie]:
        """Título exacto sin distinguir mayúsculas."""

    def list_by_metadata_source(self, source: str) -> list[Movie]: ...

    def list_file_refs(self) -> list[CatalogEntryRef]: ...

    def get_random(self, limit: int) -> list[Movie]: ...

    def get_recent(self, limit: int) -> list[Movie]: ...

    def get_by_id(self, movie_id: str) -> Movie | None: ...

    def get_by_imdb_id(self, imdb_id: str) -> Movie | None: ...

    def filter_movies(self, genres: list[str]) -> list[Movie]: ...

    def list_all(self) -> list[Movie]: ...


class IMoviePosterReader:
    """Puerto para servir pósters sin cargar la película completa."""

    def get_poster_version(self, movie_id: str) -> str | None:
        """Cambia cuando cambia la película; None si no existe."""

    def get_poster(self, movie_id: str) -> PosterImage | None:
        """None si no hay imagen incrustada válida."""


class IMovieWriter:
    """Puerto para escritura de películas"""

    def save(self, movie: Movie) -> Movie: ...

    def update(self, movie: Movie) -> Movie: ...

    def delete(self, movie_id: str) -> bool:
        """Elimina la película y todo dato de usuario que la referencie."""


class ISerieReader:
    """Puerto para lectura de series"""

    def list_paginated(self, limit: int, offset: int) -> tuple[list[Serie], int]: ...

    def search_paginated(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Serie], int]: ...

    def list_all(self) -> list[Serie]: ...

    def get_by_genre(self, genre: str) -> list[Serie]: ...

    def get_with_episodes(self, serie_id: str) -> Serie | None: ...

    def get_episode_by_id(self, episode_id: str) -> Optional["Episode"]: ...

    def find_by_name(self, name: str) -> Serie | None: ...

    def list_by_metadata_source(self, source: str) -> list[Serie]: ...

    def list_file_refs(self) -> list[CatalogEntryRef]: ...


class ISerieWriter:
    """Puerto para escritura de series"""

    def save(self, serie: Serie) -> Serie: ...

    def update(self, serie: Serie) -> Serie: ...

    def delete(self, serie_id: str) -> bool: ...

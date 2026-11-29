"""Puertos de salida - Repositorios para catálogo"""

from abc import ABC, abstractmethod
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


class IMovieReader(ABC):
    """Puerto para lectura de películas"""

    @abstractmethod
    def list_paginated(
        self, limit: int, offset: int, sort: str = "created_at", dir: str = "desc"
    ) -> tuple[list[Movie], int]: ...

    @abstractmethod
    def list_filtered(
        self, filters: "MovieFilter", limit: int, offset: int
    ) -> tuple[list[Movie], int]: ...

    @abstractmethod
    def search_paginated(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Movie], int]: ...

    @abstractmethod
    def get_by_genre(self, genre: str) -> list[Movie]: ...

    @abstractmethod
    def get_by_year(self, year: int) -> list[Movie]: ...

    @abstractmethod
    def get_optimized(self) -> list[Movie]: ...

    @abstractmethod
    def find_by_filename(self, filename: str) -> Movie | None: ...

    @abstractmethod
    def find_by_title_and_year(self, title: str, year: int | None) -> list[Movie]:
        """Título exacto sin distinguir mayúsculas."""

    @abstractmethod
    def list_by_metadata_source(self, source: str) -> list[Movie]: ...

    @abstractmethod
    def list_file_refs(self) -> list[CatalogEntryRef]: ...

    @abstractmethod
    def get_random(self, limit: int) -> list[Movie]: ...

    @abstractmethod
    def get_recent(self, limit: int) -> list[Movie]: ...

    @abstractmethod
    def get_by_id(self, movie_id: str) -> Movie | None: ...

    @abstractmethod
    def get_by_imdb_id(self, imdb_id: str) -> Movie | None: ...

    @abstractmethod
    def filter_movies(self, genres: list[str]) -> list[Movie]: ...

    @abstractmethod
    def list_all(self) -> list[Movie]: ...


class IMoviePosterReader(ABC):
    """Puerto para servir pósters sin cargar la película completa."""

    @abstractmethod
    def get_poster_version(self, movie_id: str) -> str | None:
        """Cambia cuando cambia la película; None si no existe."""

    @abstractmethod
    def get_poster(self, movie_id: str) -> PosterImage | None:
        """None si no hay imagen incrustada válida."""


class IMovieWriter(ABC):
    """Puerto para escritura de películas"""

    @abstractmethod
    def save(self, movie: Movie) -> Movie: ...

    @abstractmethod
    def update(self, movie: Movie) -> Movie: ...

    @abstractmethod
    def delete(self, movie_id: str) -> bool:
        """Elimina la película y todo dato de usuario que la referencie."""


class ISerieReader(ABC):
    """Puerto para lectura de series"""

    @abstractmethod
    def list_paginated(self, limit: int, offset: int) -> tuple[list[Serie], int]: ...

    @abstractmethod
    def search_paginated(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Serie], int]: ...

    @abstractmethod
    def list_all(self) -> list[Serie]: ...

    @abstractmethod
    def get_by_genre(self, genre: str) -> list[Serie]: ...

    @abstractmethod
    def get_by_id(self, serie_id: str) -> Serie | None: ...

    @abstractmethod
    def get_with_episodes(self, serie_id: str) -> Serie | None: ...

    @abstractmethod
    def get_episode_by_id(self, episode_id: str) -> Optional["Episode"]: ...

    @abstractmethod
    def find_by_name(self, name: str) -> Serie | None: ...

    @abstractmethod
    def list_by_metadata_source(self, source: str) -> list[Serie]: ...

    @abstractmethod
    def list_file_refs(self) -> list[CatalogEntryRef]: ...


class ISeriePosterReader(ABC):
    """Puerto de lectura de los pósters de series."""

    @abstractmethod
    def get_poster_version(self, serie_id: str) -> str | None:
        """Marca que cambia con la serie; None si no existe."""

    @abstractmethod
    def get_poster(self, serie_id: str) -> PosterImage | None: ...


class ISerieWriter(ABC):
    """Puerto para escritura de series"""

    @abstractmethod
    def save(self, serie: Serie) -> Serie: ...

    @abstractmethod
    def update(self, serie: Serie) -> Serie:
        """Cambiar la URL del póster descarta la imagen guardada."""

    @abstractmethod
    def save_poster(self, serie_id: str, poster: PosterImage) -> None: ...

    @abstractmethod
    def delete(self, serie_id: str) -> bool: ...


class IMovieRepository(IMovieReader, IMoviePosterReader, IMovieWriter):
    """Lectura, pósters y escritura de películas."""


class ISerieRepository(ISerieReader, ISeriePosterReader, ISerieWriter):
    """Lectura, pósters y escritura de series."""

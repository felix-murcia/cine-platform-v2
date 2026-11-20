"""Dominio del catálogo"""

from src.catalog.domain.models import Episode, Movie, Serie
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)
from src.catalog.domain.ports.out.services import IMetadataProvider

__all__ = [
    "Episode",
    "IMetadataProvider",
    "IMovieReader",
    "IMovieWriter",
    "ISerieReader",
    "ISerieWriter",
    "Movie",
    "Serie",
]

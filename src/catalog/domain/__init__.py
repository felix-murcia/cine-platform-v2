"""Dominio del catálogo"""
from src.catalog.domain.models import Movie, Serie, Episode
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)
from src.catalog.domain.ports.out.services import IMetadataProvider

__all__ = [
    "Movie",
    "Serie",
    "Episode",
    "IMovieReader",
    "IMovieWriter",
    "ISerieReader",
    "ISerieWriter",
    "IMetadataProvider",
]
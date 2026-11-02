"""Caso de uso: listar películas recientes para la sección Novedades."""
from typing import List

from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader
from src.shared.kernel.pagination import DEFAULT_LIMIT


class ListRecentMoviesUseCase:
    """Recupera las películas más recientes (ordenadas por fecha de alta)."""

    DEFAULT_LIMIT = DEFAULT_LIMIT

    def __init__(self, movie_reader: IMovieReader):
        self._movie_reader = movie_reader

    def execute(self, limit: int = DEFAULT_LIMIT) -> List[Movie]:
        """Devuelve las `limit` películas más recientes."""
        return self._movie_reader.get_recent(limit=limit)

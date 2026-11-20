"""Caso de uso US-004: Consultar catálogo"""

from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader
from src.shared.kernel.page import Page
from src.shared.kernel.pagination import DEFAULT_LIMIT, validate_pagination


class ListMoviesUseCase:
    """Lista el catálogo de películas con paginación delegada al adaptador."""

    DEFAULT_LIMIT = DEFAULT_LIMIT

    def __init__(self, movie_reader: IMovieReader):
        self._movie_reader = movie_reader

    def execute(self, limit: int = DEFAULT_LIMIT, offset: int = 0) -> Page[Movie]:
        """
        Recupera una página del catálogo.

        Args:
            limit: Tamaño de página (1..100).
            offset: Desplazamiento desde el inicio (>= 0).

        Returns:
            Página con los elementos y el total disponible.

        Raises:
            ValueError: si la paginación es inválida.
        """
        validate_pagination(limit, offset)
        items, total = self._movie_reader.list_paginated(limit, offset)
        return Page(items=items, total=total, limit=limit, offset=offset)

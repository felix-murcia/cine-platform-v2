"""Caso de uso US-006: Filtrar catálogo"""

from src.catalog.domain.filters import MovieFilter
from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader
from src.shared.kernel.page import Page
from src.shared.kernel.pagination import DEFAULT_LIMIT, validate_pagination


class FilterMoviesUseCase:
    """Filtra el catálogo combinando múltiples criterios."""

    DEFAULT_LIMIT = DEFAULT_LIMIT

    def __init__(self, movie_reader: IMovieReader):
        self._movie_reader = movie_reader

    def execute(
        self,
        filters: MovieFilter,
        limit: int = DEFAULT_LIMIT,
        offset: int = 0,
    ) -> Page[Movie]:
        """
        Recupera una página del catálogo aplicando los filtros indicados.

        Los criterios se combinan entre sí (AND). Un filtro vacío equivale a
        listar el catálogo completo.

        Args:
            filters: Criterios combinables de filtrado.
            limit: Tamaño de página (1..100).
            offset: Desplazamiento desde el inicio (>= 0).

        Returns:
            Página de películas que cumplen todos los criterios.

        Raises:
            ValueError: si los filtros o la paginación son inválidos.
        """
        filters.validate()
        validate_pagination(limit, offset)
        normalized = filters.normalized()
        items, total = self._movie_reader.list_filtered(normalized, limit, offset)
        return Page(items=items, total=total, limit=limit, offset=offset)

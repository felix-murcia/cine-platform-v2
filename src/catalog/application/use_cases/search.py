"""Caso de uso US-005: Buscar contenido"""

from src.catalog.application.dtos import SearchResult
from src.catalog.domain.ports.out.repositories import IMovieReader, ISerieReader
from src.shared.kernel.page import Page
from src.shared.kernel.pagination import DEFAULT_LIMIT, validate_pagination


class SearchUseCase:
    """Busca películas y series por texto, con paginación."""

    DEFAULT_LIMIT = DEFAULT_LIMIT

    def __init__(self, movie_reader: IMovieReader, serie_reader: ISerieReader):
        self._movie_reader = movie_reader
        self._serie_reader = serie_reader

    def execute(
        self, query: str, limit: int = DEFAULT_LIMIT, offset: int = 0
    ) -> SearchResult:
        """
        Busca contenido por texto.

        Args:
            query: Término de búsqueda; se normaliza con strip().
            limit: Tamaño de página (1..100).
            offset: Desplazamiento desde el inicio (>= 0).

        Returns:
            Resultado con páginas de películas y series. Una consulta vacía
            devuelve un resultado vacío sin consultar los adaptadores.

        Raises:
            ValueError: si la paginación es inválida.
        """
        validate_pagination(limit, offset)
        term = (query or "").strip()
        if not term:
            return SearchResult(
                movies=Page(items=[], total=0, limit=limit, offset=offset),
                series=Page(items=[], total=0, limit=limit, offset=offset),
            )

        movie_items, movie_total = self._movie_reader.search_paginated(
            term, limit, offset
        )
        serie_items, serie_total = self._serie_reader.search_paginated(
            term, limit, offset
        )
        return SearchResult(
            movies=Page(
                items=movie_items, total=movie_total, limit=limit, offset=offset
            ),
            series=Page(
                items=serie_items, total=serie_total, limit=limit, offset=offset
            ),
        )

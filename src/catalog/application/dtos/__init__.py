"""DTO de resultados de búsqueda"""

from dataclasses import dataclass

from src.catalog.domain.models import Movie, Serie
from src.shared.kernel.page import Page


@dataclass(frozen=True)
class SearchResult:
    """Resultado de búsqueda con películas y series paginadas."""

    movies: Page[Movie]
    series: Page[Serie]

    @property
    def total(self) -> int:
        return self.movies.total + self.series.total

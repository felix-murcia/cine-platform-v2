"""Tests TDD para US-006: Filtrar catálogo"""
from src.catalog.application.use_cases.filter_movies import FilterMoviesUseCase
from src.catalog.domain.filters import MovieFilter
from src.catalog.domain.models import Movie


class FakeMovieReader:
    def __init__(self, movies, total=None):
        self._movies = movies
        self._total = total if total is not None else len(movies)
        self.calls = []

    def list_filtered(self, filters, limit, offset):
        self.calls.append((filters, limit, offset))
        return self._movies, self._total


class TestUS006FilterCatalog:
    """US-006 - Filtrar catálogo"""

    def test_filter_by_genre(self):
        """RED: Debe filtrar por género"""
        reader = FakeMovieReader([Movie(title="Dune", genre="Sci-Fi")], total=1)
        use_case = FilterMoviesUseCase(reader)

        result = use_case.execute(MovieFilter(genre="Sci-Fi"))

        assert len(result.items) == 1
        assert reader.calls[0][0].genre == "Sci-Fi"

    def test_filters_can_be_combined(self):
        """RED: Varios filtros deben combinarse en una sola petición"""
        reader = FakeMovieReader([], total=0)
        use_case = FilterMoviesUseCase(reader)

        use_case.execute(
            MovieFilter(genre="Sci-Fi", year=2021, optimized_only=True)
        )

        sent_filter, _, _ = reader.calls[0]
        assert sent_filter.genre == "Sci-Fi"
        assert sent_filter.year == 2021
        assert sent_filter.optimized_only is True

    def test_empty_filter_returns_catalog(self):
        """RED: Sin filtros debe listar el catálogo completo"""
        reader = FakeMovieReader([Movie(title="X")], total=50)
        use_case = FilterMoviesUseCase(reader)

        result = use_case.execute(MovieFilter())

        assert result.total == 50
        assert reader.calls[0][0].is_empty() is True

    def test_blank_genre_is_normalized_to_none(self):
        """RED: Género vacío equivale a no filtrar"""
        reader = FakeMovieReader([])
        use_case = FilterMoviesUseCase(reader)

        use_case.execute(MovieFilter(genre="   "))

        assert reader.calls[0][0].genre is None
        assert reader.calls[0][0].is_empty() is True

    def test_rejects_invalid_year(self):
        """RED: Años imposibles deben rechazarse"""
        reader = FakeMovieReader([])
        use_case = FilterMoviesUseCase(reader)

        try:
            use_case.execute(MovieFilter(year=1200))
            assert False, "Debe rechazar year < 1888"
        except ValueError:
            pass

    def test_pagination_applies_with_filters(self):
        """RED: Paginación válida se propaga al adaptador"""
        reader = FakeMovieReader([], total=0)
        use_case = FilterMoviesUseCase(reader)

        use_case.execute(MovieFilter(genre="Drama"), limit=5, offset=15)

        assert reader.calls[0][1:] == (5, 15)
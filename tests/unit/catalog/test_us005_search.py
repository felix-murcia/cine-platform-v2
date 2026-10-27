"""Tests TDD para US-005: Buscar contenido"""
from src.catalog.application.use_cases.search import SearchUseCase
from src.catalog.domain.models import Movie, Serie


class FakeMovieReader:
    def __init__(self, movies, total=None):
        self._movies = movies
        self._total = total if total is not None else len(movies)
        self.calls = []

    def search_paginated(self, query, limit, offset):
        self.calls.append((query, limit, offset))
        return self._movies, self._total


class FakeSerieReader:
    def __init__(self, series, total=None):
        self._series = series
        self._total = total if total is not None else len(series)
        self.calls = []

    def search_paginated(self, query, limit, offset):
        self.calls.append((query, limit, offset))
        return self._series, self._total


class TestUS005SearchContent:
    """US-005 - Buscar contenido"""

    def test_search_returns_movies_and_series(self):
        """RED: Debe devolver resultados de películas y series"""
        movies = [Movie(title="Inception")]
        series = [Serie(name="Dark")]
        use_case = SearchUseCase(FakeMovieReader(movies), FakeSerieReader(series))

        result = use_case.execute("in")

        assert [m.title for m in result.movies.items] == ["Inception"]
        assert [s.name for s in result.series.items] == ["Dark"]
        assert result.total == 2

    def test_empty_query_returns_empty_without_hitting_repositories(self):
        """RED: Búsqueda vacía gestionada sin consultar adaptadores"""
        movie_reader = FakeMovieReader([Movie(title="X")])
        serie_reader = FakeSerieReader([Serie(name="Y")])
        use_case = SearchUseCase(movie_reader, serie_reader)

        result = use_case.execute("   ")

        assert result.movies.items == []
        assert result.series.items == []
        assert result.total == 0
        assert movie_reader.calls == []
        assert serie_reader.calls == []

    def test_pagination_delegated_to_repositories(self):
        """RED: La paginación debe llegar a ambos adaptadores"""
        movie_reader = FakeMovieReader([], total=0)
        serie_reader = FakeSerieReader([], total=0)
        use_case = SearchUseCase(movie_reader, serie_reader)

        use_case.execute("dune", limit=5, offset=10)

        assert movie_reader.calls == [("dune", 5, 10)]
        assert serie_reader.calls == [("dune", 5, 10)]

    def test_query_is_trimmed(self):
        """RED: La consulta debe normalizarse antes de buscar"""
        movie_reader = FakeMovieReader([])
        serie_reader = FakeSerieReader([])
        use_case = SearchUseCase(movie_reader, serie_reader)

        use_case.execute("  dune  ")

        assert movie_reader.calls == [("dune", 20, 0)]

    def test_rejects_invalid_pagination(self):
        """RED: Paginación inválida debe rechazarse"""
        use_case = SearchUseCase(FakeMovieReader([]), FakeSerieReader([]))

        try:
            use_case.execute("dune", limit=0)
            assert False, "Debe rechazar limit <= 0"
        except ValueError:
            pass

        try:
            use_case.execute("dune", offset=-1)
            assert False, "Debe rechazar offset negativo"
        except ValueError:
            pass
"""Tests TDD para US-004: Consultar catálogo"""
from src.catalog.application.use_cases.list_movies import ListMoviesUseCase
from src.catalog.domain.models import Movie
from src.shared.kernel.page import Page


class FakeMovieReader:
    """Fake repository que registra la paginación recibida."""

    def __init__(self, movies, total=None):
        self._movies = movies
        self._total = total if total is not None else len(movies)
        self.calls = []

    def list_paginated(self, limit: int, offset: int):
        self.calls.append(("list_paginated", limit, offset))
        return self._movies, self._total

    def get_by_genre(self, genre):
        self.calls.append(("get_by_genre", genre))
        return self._movies


class TestUS004ConsultCatalog:
    """US-004 - Consultar catálogo"""

    def test_list_movies_returns_page(self):
        """RED: Debe devolver una página con metadatos"""
        movies = [Movie(title="Inception", year=2010), Movie(title="Dune", year=2021)]
        reader = FakeMovieReader(movies, total=42)

        use_case = ListMoviesUseCase(reader)
        result = use_case.execute(limit=2, offset=0)

        assert isinstance(result, Page)
        assert len(result.items) == 2
        assert result.total == 42
        assert result.limit == 2
        assert result.offset == 0

    def test_pagination_pushed_to_repository(self):
        """RED: La paginación debe delegarse al adaptador (rendimiento)"""
        reader = FakeMovieReader([Movie(title="Dune")], total=100)

        use_case = ListMoviesUseCase(reader)
        use_case.execute(limit=10, offset=20)

        assert reader.calls == [("list_paginated", 10, 20)]

    def test_page_exposes_navigation(self):
        """RED: La página debe informar si hay más resultados"""
        reader = FakeMovieReader([Movie(title="Dune")], total=100)

        result = ListMoviesUseCase(reader).execute(limit=10, offset=20)

        assert result.has_next is True
        assert result.has_previous is True

    def test_rejects_invalid_pagination(self):
        """RED: Límites inválidos deben rechazarse"""
        reader = FakeMovieReader([])

        use_case = ListMoviesUseCase(reader)

        try:
            use_case.execute(limit=0, offset=0)
            assert False, "Debe rechazar limit <= 0"
        except ValueError:
            pass

        try:
            use_case.execute(limit=10, offset=-1)
            assert False, "Debe rechazar offset negativo"
        except ValueError:
            pass
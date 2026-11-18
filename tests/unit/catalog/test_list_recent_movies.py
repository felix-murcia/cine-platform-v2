"""Tests TDD para ListRecentMoviesUseCase (sección Novedades)."""
from src.catalog.application.use_cases.list_recent_movies import ListRecentMoviesUseCase
from src.catalog.domain.models import Movie


class FakeMovieReader:
    def __init__(self, movies):
        self._movies = movies
        self.calls = []

    def get_recent(self, limit: int):
        self.calls.append(("get_recent", limit))
        return self._movies[:limit]


class TestListRecentMovies:
    def test_returns_recent_movies_limited(self):
        movies = [Movie(title=f"Película {i}", year=2024) for i in range(5)]
        reader = FakeMovieReader(movies)

        result = ListRecentMoviesUseCase(reader).execute(limit=3)

        assert len(result) == 3
        assert [m.title for m in result] == ["Película 0", "Película 1", "Película 2"]

    def test_delegates_limit_to_reader(self):
        reader = FakeMovieReader([Movie(title="X", year=2024)])
        ListRecentMoviesUseCase(reader).execute(limit=10)
        assert reader.calls == [("get_recent", 10)]

    def test_default_limit(self):
        reader = FakeMovieReader([Movie(title="X", year=2024)])
        ListRecentMoviesUseCase(reader).execute()
        assert reader.calls == [("get_recent", 20)]

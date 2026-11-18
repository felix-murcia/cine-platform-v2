"""Tests TDD para ListMoviesByGenreUseCase (carruseles por categoría)"""
from src.catalog.application.use_cases.list_movies_by_genre import ListMoviesByGenreUseCase
from src.catalog.domain.models import Movie


class FakeMovieReader:
    def __init__(self, movies):
        self._movies = movies
        self.calls = []

    def list_paginated(self, limit: int, offset: int):
        self.calls.append(("list_paginated", limit, offset))
        return self._movies, len(self._movies)


class TestListMoviesByGenre:
    def test_groups_movies_by_genre(self):
        movies = [
            Movie(title="Die Hard", genre="action"),
            Movie(title="Mad Max", genre="action"),
            Movie(title="The Matrix", genre="sci_fi"),
            Movie(title="Inception", genre="sci_fi"),
            Movie(title="When Harry Met Sally", genre="comedia"),
            Movie(title="No Genre", genre=None),
        ]
        reader = FakeMovieReader(movies)
        result = ListMoviesByGenreUseCase(reader).execute()

        assert set(result.keys()) == {"action", "sci_fi", "comedia", "Sin categoría"}
        assert [m.title for m in result["action"]] == ["Die Hard", "Mad Max"]
        assert [m.title for m in result["sci_fi"]] == ["The Matrix", "Inception"]
        assert [m.title for m in result["comedia"]] == ["When Harry Met Sally"]
        assert [m.title for m in result["Sin categoría"]] == ["No Genre"]

    def test_empty_when_no_movies(self):
        reader = FakeMovieReader([])
        result = ListMoviesByGenreUseCase(reader).execute()
        assert result == {}

    def test_delegates_to_reader(self):
        reader = FakeMovieReader([Movie(title="X", genre="action")])
        ListMoviesByGenreUseCase(reader).execute()
        assert reader.calls == [("list_paginated", 10000, 0)]

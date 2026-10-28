"""Tests TDD para actualizar películas"""
from dataclasses import dataclass
from typing import Optional

from src.catalog.application.use_cases.update_movie import UpdateMovieUseCase
from src.catalog.domain.models import Movie
from src.shared.exceptions import NotFoundException


@dataclass
class MovieUpdatePayload:
    """Payload de entrada parcial para actualizar una película."""

    title: Optional[str] = None
    year: Optional[int] = None
    plot: Optional[str] = None
    genre: Optional[str] = None


class FakeMovieReader:
    """Fake repository en memoria para lectura de películas."""

    def __init__(self, movie: Optional[Movie] = None):
        self._movie = movie

    def get_by_id(self, movie_id: str):
        return self._movie


class FakeMovieWriter:
    """Fake repository en memoria para escritura de películas."""

    def __init__(self):
        self.updated = None

    def save(self, movie: Movie) -> Movie:
        return movie

    def update(self, movie: Movie) -> Movie:
        self.updated = movie
        return movie

    def delete(self, movie_id: str) -> bool:
        return False


class TestUpdateMovieUseCase:
    """Actualizar película"""

    def test_updates_fields_of_existing_movie(self):
        """RED: Debe aplicar solo los campos enviados y devolver la entidad actualizada"""
        existing = Movie(title="Old Title", year=1999, plot="old plot")
        reader = FakeMovieReader(existing)
        writer = FakeMovieWriter()
        use_case = UpdateMovieUseCase(reader, writer)
        payload = MovieUpdatePayload(title="New Title", plot="new plot")

        result = use_case.execute("movie-1", payload)

        assert result is existing
        assert writer.updated is existing
        assert result.title == "New Title"
        assert result.plot == "new plot"
        assert result.year == 1999  # campo no enviado se preserva

    def test_raises_not_found_when_movie_missing(self):
        """RED: Película inexistente debe lanzar NotFoundException"""
        reader = FakeMovieReader(None)
        writer = FakeMovieWriter()
        use_case = UpdateMovieUseCase(reader, writer)

        try:
            use_case.execute("missing", MovieUpdatePayload(title="x"))
            assert False, "Debe lanzar NotFoundException"
        except NotFoundException as exc:
            assert exc.entity == "Movie"
            assert exc.entity_id == "missing"

    def test_rejects_empty_movie_id(self):
        """RED: Un identificador vacío no es actualizable"""
        reader = FakeMovieReader(Movie(title="x"))
        writer = FakeMovieWriter()
        use_case = UpdateMovieUseCase(reader, writer)

        try:
            use_case.execute("   ", MovieUpdatePayload(title="x"))
            assert False, "Debe rechazar id vacío"
        except ValueError:
            pass

        assert writer.updated is None

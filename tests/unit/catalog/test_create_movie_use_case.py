"""Tests TDD para crear películas"""
from dataclasses import dataclass, field
from typing import Optional

from src.catalog.application.use_cases.create_movie import CreateMovieUseCase
from src.catalog.domain.models import Movie


@dataclass
class MoviePayload:
    """Payload de entrada para crear una película."""

    title: str = ""
    year: Optional[int] = None
    plot: Optional[str] = None
    genre: Optional[str] = None
    director: Optional[str] = None
    imdb_id: Optional[str] = None


class FakeMovieWriter:
    """Fake repository en memoria para IMovieWriter."""

    def __init__(self):
        self.saved = None

    def save(self, movie: Movie) -> Movie:
        self.saved = movie
        return movie

    def update(self, movie: Movie) -> Movie:
        return movie

    def delete(self, movie_id: str) -> bool:
        return False


class TestCreateMovieUseCase:
    """Crear película"""

    def test_creates_movie_with_valid_payload(self):
        """RED: Debe construir la entidad y delegar el guardado al writer"""
        writer = FakeMovieWriter()
        use_case = CreateMovieUseCase(writer)
        payload = MoviePayload(
            title="Inception", year=2010, plot="Sueños dentro de sueños",
            genre="Sci-Fi", director="Christopher Nolan", imdb_id="tt1375666",
        )

        movie = use_case.execute(payload)

        assert isinstance(movie, Movie)
        assert movie.title == "Inception"
        assert movie.year == 2010
        assert movie.plot == "Sueños dentro de sueños"
        assert movie.genre == "Sci-Fi"
        assert movie.director == "Christopher Nolan"
        assert movie.imdb_id == "tt1375666"
        assert writer.saved is movie

    def test_rejects_empty_title(self):
        """RED: Un título vacío no puede crear una película"""
        writer = FakeMovieWriter()
        use_case = CreateMovieUseCase(writer)

        try:
            use_case.execute(MoviePayload(title="   "))
            assert False, "Debe rechazar título vacío"
        except ValueError:
            pass

        assert writer.saved is None

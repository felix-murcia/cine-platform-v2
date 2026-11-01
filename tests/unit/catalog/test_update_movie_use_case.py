"""Tests TDD para actualizar películas"""
from dataclasses import dataclass
from typing import Optional

from pydantic import BaseModel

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


class PydanticMovieUpdatePayload(BaseModel):
    """Payload parcial que distingue campo omitido de campo enviado como null."""

    title: Optional[str] = None
    year: Optional[int] = None
    runtime: Optional[int] = None
    imdb_rating: Optional[float] = None
    duration: Optional[int] = None
    size: Optional[int] = None
    plot: Optional[str] = None


class TestUpdateMovieUseCaseCamposVaciados:
    """R-32: un campo opcional enviado como null debe poder vaciarse."""

    def test_vaciar_campo_numerico_con_none(self):
        """RED: runtime=null debe borrar el valor, no ignorarse."""
        existing = Movie(title="Dune", runtime=155, imdb_rating=8.0)
        use_case = UpdateMovieUseCase(FakeMovieReader(existing), FakeMovieWriter())
        payload = PydanticMovieUpdatePayload(runtime=None)

        result = use_case.execute("movie-1", payload)

        assert result.runtime is None
        assert result.imdb_rating == 8.0  # campo no enviado se preserva

    def test_vaciar_varios_numericos(self):
        """RED: cada numérico enviado como null se vacía de forma independiente."""
        existing = Movie(title="Dune", year=2021, runtime=155, imdb_rating=8.0,
                         duration=9300, size=1_500_000_000)
        use_case = UpdateMovieUseCase(FakeMovieReader(existing), FakeMovieWriter())
        payload = PydanticMovieUpdatePayload(year=None, duration=None, size=None)

        result = use_case.execute("movie-1", payload)

        assert result.year is None
        assert result.duration is None
        assert result.size is None
        assert result.runtime == 155
        assert result.imdb_rating == 8.0

    def test_title_enviado_como_none_no_borra_el_titulo(self):
        """RED: title es obligatorio; un null no debe dejar la película sin título."""
        existing = Movie(title="Dune")
        use_case = UpdateMovieUseCase(FakeMovieReader(existing), FakeMovieWriter())
        payload = PydanticMovieUpdatePayload(title=None)

        result = use_case.execute("movie-1", payload)

        assert result.title == "Dune"

    def test_campo_de_texto_vaciado_con_string_vacio(self):
        """RED: enviar "" sigue borrando el texto (comportamiento actual)."""
        existing = Movie(title="Dune", plot="old")
        use_case = UpdateMovieUseCase(FakeMovieReader(existing), FakeMovieWriter())
        payload = PydanticMovieUpdatePayload(plot="")

        result = use_case.execute("movie-1", payload)

        assert result.plot == ""

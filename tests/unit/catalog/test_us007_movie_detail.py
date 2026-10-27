"""Tests TDD para US-007: Ver ficha de contenido"""
from src.catalog.application.use_cases.get_movie_detail import GetMovieDetailUseCase
from src.catalog.domain.models import Movie
from src.shared.exceptions import NotFoundException


class FakeMovieReader:
    def __init__(self, movie):
        self._movie = movie
        self.calls = []

    def get_by_id(self, movie_id):
        self.calls.append(movie_id)
        return self._movie


class TestUS007MovieDetail:
    """US-007 - Ver ficha de contenido"""

    def test_returns_movie_metadata(self):
        """RED: La ficha debe incluir los metadatos de la película"""
        movie = Movie(
            id=None,
            title="Inception",
            year=2010,
            plot="Un ladrón que roba secretos",
            genre="Sci-Fi",
            director="Christopher Nolan",
            imdb_rating=8.8,
        )
        use_case = GetMovieDetailUseCase(FakeMovieReader(movie))

        result = use_case.execute("movie-1")

        assert result.title == "Inception"
        assert result.plot == "Un ladrón que roba secretos"
        assert result.imdb_rating == 8.8

    def test_returns_associated_images(self):
        """RED: La ficha debe conservar las imágenes asociadas"""
        movie = Movie(
            title="Dune",
            poster="https://img/dune-poster.jpg",
            thumbnail="https://img/dune-thumb.jpg",
        )
        use_case = GetMovieDetailUseCase(FakeMovieReader(movie))

        result = use_case.execute("movie-2")

        assert result.poster == "https://img/dune-poster.jpg"
        assert result.thumbnail == "https://img/dune-thumb.jpg"

    def test_raises_not_found_for_unknown_movie(self):
        """RED: Película inexistente debe producir NotFoundException"""
        use_case = GetMovieDetailUseCase(FakeMovieReader(None))

        try:
            use_case.execute("missing")
            assert False, "Debe lanzar NotFoundException"
        except NotFoundException:
            pass

    def test_rejects_blank_id(self):
        """RED: Un identificador vacío no es consultable"""
        reader = FakeMovieReader(None)
        use_case = GetMovieDetailUseCase(reader)

        try:
            use_case.execute("   ")
            assert False, "Debe rechazar id vacío"
        except ValueError:
            pass

        assert reader.calls == []

    def test_movie_reports_player_access(self):
        """RED: La ficha debe indicar si hay acceso directo al reproductor"""
        playable = Movie(title="X", path="/media/x.mkv")
        not_playable = Movie(title="Y")

        assert playable.is_playable() is True
        assert not_playable.is_playable() is False
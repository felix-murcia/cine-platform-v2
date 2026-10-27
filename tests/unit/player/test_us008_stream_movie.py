"""Tests TDD para US-008: Reproducir contenido"""
from src.player.application.use_cases.stream_movie import StreamMovieUseCase
from src.player.domain.models import MediaType, Progress
from src.catalog.domain.models import Movie
from src.shared.exceptions import ContentNotPlayableException, NotFoundException


class FakeMovieReader:
    def __init__(self, movie):
        self._movie = movie

    def get_by_id(self, movie_id):
        return self._movie


class FakeProgressRepository:
    def __init__(self, progress=None):
        self._progress = progress
        self.calls = []

    def get_by_user_and_media(self, user_id, media_type, media_id):
        self.calls.append((user_id, media_type, media_id))
        return self._progress


class FakeFileFinder:
    def __init__(self, exists=True, size=1024):
        self._exists = exists
        self._size = size
        self.calls = []

    def file_exists(self, path):
        self.calls.append(path)
        return self._exists

    def get_file_size(self, path):
        return self._size


def build_use_case(movie=None, progress=None, exists=True):
    return StreamMovieUseCase(
        FakeMovieReader(movie),
        FakeProgressRepository(progress),
        FakeFileFinder(exists=exists),
    )


class TestUS008StreamContent:
    """US-008 - Reproducir contenido"""

    def test_returns_valid_stream_source(self):
        """RED: Debe devolver una fuente de reproducción válida"""
        movie = Movie(title="Dune", path="/media/dune.mkv")
        use_case = build_use_case(movie=movie)

        result = use_case.execute("movie-1", "user-1")

        assert result.movie.title == "Dune"
        assert result.stream_path == "/api/v1/player/stream/movie/movie-1"
        assert result.file_size == 1024

    def test_includes_previous_progress(self):
        """RED: Debe recuperar el progreso del usuario"""
        movie = Movie(title="Dune", path="/media/dune.mkv")
        progress = Progress(position=300, duration=1000)
        use_case = build_use_case(movie=movie, progress=progress)

        result = use_case.execute("movie-1", "user-1")

        assert result.progress.position == 300

    def test_missing_movie_raises_not_found(self):
        """RED: Película inexistente debe fallar con NotFoundException"""
        use_case = build_use_case(movie=None)

        try:
            use_case.execute("missing", "user-1")
            assert False, "Debe lanzar NotFoundException"
        except NotFoundException:
            pass

    def test_missing_file_raises_not_playable(self):
        """RED: Error de reproducción gestionado si el archivo no existe"""
        movie = Movie(title="Dune", path="/media/dune.mkv")
        use_case = build_use_case(movie=movie, exists=False)

        try:
            use_case.execute("movie-1", "user-1")
            assert False, "Debe lanzar ContentNotPlayableException"
        except ContentNotPlayableException:
            pass

    def test_rejects_empty_identifiers(self):
        """RED: Identificadores vacíos deben rechazarse"""
        use_case = build_use_case(movie=Movie(title="Dune", path="/x.mkv"))

        try:
            use_case.execute("", "user-1")
            assert False, "Debe rechazar movie_id vacío"
        except ValueError:
            pass

        try:
            use_case.execute("movie-1", "")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass
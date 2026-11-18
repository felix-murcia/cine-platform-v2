"""Tests TDD - GetSubtitlesUseCase (caso de uso para obtener subtítulos de un medio)."""
from src.player.application.use_cases.get_subtitles import GetSubtitlesUseCase
from src.player.domain.models import MediaType


class FakeMovieReader:
    def __init__(self, movie):
        self._movie = movie

    def get_by_id(self, movie_id):
        return self._movie


class FakeSerieReader:
    def __init__(self, episode):
        self._episode = episode

    def get_episode_by_id(self, episode_id):
        return self._episode


class FakeStorage:
    def __init__(self, media_file=None):
        self._media_file = media_file

    def resolve(self, relative_path):
        return self._media_file


class FakeSubtitleService:
    def __init__(self, vtt_path=None):
        self._vtt_path = vtt_path
        self.calls = []

    def get_or_extract(self, file_path, language, cache_dir, imdb_id=None, title=None, year=None):
        self.calls.append((file_path, language, cache_dir, imdb_id, title, year))
        return self._vtt_path


class FakeMediaFile:
    def __init__(self, path, size=1024, mime_type="video/mp4"):
        self.path = path
        self.size = size
        self.mime_type = mime_type


class TestGetSubtitlesUseCase:
    """GetSubtitlesUseCase - obtiene la ruta del VTT para un medio."""

    def test_devuelve_ruta_vtt_para_pelicula(self):
        """RED: devuelve la ruta del VTT para una película."""
        movie = FakeMediaFile(path="/media/movies/dune.mkv")
        entity = type("Movie", (), {"path": "movies/dune.mkv", "id": "m-1"})()
        storage = FakeStorage(media_file=movie)
        subtitle_service = FakeSubtitleService(vtt_path="/tmp/cache/sub_abcd_es.vtt")
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = GetSubtitlesUseCase(uow, storage, subtitle_service, cache_dir="/tmp/cache")
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result == "/tmp/cache/sub_abcd_es.vtt"
        subtitle_service.calls[0][0] == "/media/movies/dune.mkv"

    def test_devuelve_none_si_no_hay_subtitulos(self):
        """RED: si no hay subtítulos disponibles, devuelve None."""
        entity = type("Movie", (), {"path": "movies/dune.mkv", "id": "m-1"})()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path=None)
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = GetSubtitlesUseCase(uow, storage, subtitle_service, cache_dir="/tmp/cache")
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result is None

    def test_pelicula_no_encontrada_devuelve_none(self):
        """RED: si la película no existe en catálogo, devuelve None."""
        storage = FakeStorage()
        subtitle_service = FakeSubtitleService()
        uow = type("UoW", (), {"movies": FakeMovieReader(None)})()

        use_case = GetSubtitlesUseCase(uow, storage, subtitle_service, cache_dir="/tmp/cache")
        result = use_case.execute(MediaType.MOVIE.value, "missing", "es")

        assert result is None

    def test_episodio_usa_serie_repo(self):
        """RED: para episodios usa uow.series.get_episode_by_id."""
        entity = type("Episode", (), {"path": "series/s1/s01e01.mkv", "id": "e-1"})()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/series/s1/s01e01.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path="/tmp/cache/sub_es.vtt")
        uow = type("UoW", (), {"series": FakeSerieReader(entity)})()

        use_case = GetSubtitlesUseCase(uow, storage, subtitle_service, cache_dir="/tmp/cache")
        result = use_case.execute(MediaType.EPISODE.value, "e-1", "es")

        assert result == "/tmp/cache/sub_es.vtt"

    def test_pasa_metadatos_del_catalogo_a_subtitle_service(self):
        """RED: pasa imdb_id/title/año de la entidad para búsqueda precisa en OpenSubtitles."""
        entity = type("Movie", (), {
            "path": "movies/the_burrowers.mkv",
            "id": "m-1",
            "imdb_id": "tt1234567",
            "title": "The Burrowers",
            "year": 2008,
        })()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/the_burrowers.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path=None)
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = GetSubtitlesUseCase(uow, storage, subtitle_service, cache_dir="/tmp/cache")
        use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        # Verificar que se pasaron los metadatos del catálogo
        _, _, _, imdb_id, title, year = subtitle_service.calls[0]
        assert imdb_id == "tt1234567"
        assert title == "The Burrowers"
        assert year == 2008

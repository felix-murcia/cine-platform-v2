"""Tests TDD - AutoSyncSubtitlesUseCase (descarga y sincroniza subtítulos automáticamente)."""
import os

from src.player.application.use_cases.auto_sync_subtitles import AutoSyncSubtitlesUseCase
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
    """Simula descarga/extracción de subtítulo. Retorna None si no hay."""
    def __init__(self, vtt_path=None, should_sync=True):
        self._vtt_path = vtt_path
        self._should_sync = should_sync
        self.calls = []
        self.sync_calls = []

    def get_or_extract(self, file_path, language, cache_dir, imdb_id=None, title=None, year=None):
        self.calls.append((file_path, language, cache_dir, imdb_id, title, year))
        return self._vtt_path

    def sync_subtitle(self, vtt_path, output_path, video_path=None):
        self.sync_calls.append((vtt_path, output_path, video_path))
        if not self._should_sync:
            return False
        # Simula escritura del VTT sincronizado
        import os
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n00:00:01.000 --> 00:00:05.000\nSincronizado automáticamente\n")
        return output_path


class FakeMediaFile:
    def __init__(self, path, size=1024, mime_type="video/mp4"):
        self.path = path
        self.size = size
        self.mime_type = mime_type


class TestAutoSyncSubtitlesUseCase:
    """AutoSyncSubtitlesUseCase - descarga y sincroniza subtítulos de un medio."""

    def test_sincroniza_subtitulo_para_pelicula(self, tmp_path):
        """RED: descarga el subtítulo y lo guarda sincronizado en caché."""
        entity = type("Movie", (), {
            "path": "movies/dune.mkv",
            "id": "m-1",
            "imdb_id": "tt123",
            "title": "Dune",
            "year": 2021,
        })()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path="/tmp/cache/sub_abcd_es.vtt")
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(uow, storage, subtitle_service, cache_dir=str(tmp_path))
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result is not None
        assert result.endswith(".vtt")
        # El servicio de sincronización fue invocado
        assert len(subtitle_service.sync_calls) == 1

    def test_devuelve_none_si_no_hay_subtitulos(self, tmp_path):
        """RED: si no hay subtítulos disponibles, devuelve None."""
        entity = type("Movie", (), {"path": "movies/dune.mkv", "id": "m-1"})()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path=None)
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(uow, storage, subtitle_service, cache_dir=str(tmp_path))
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result is None

    def test_devuelve_none_si_no_se_puede_sincronizar(self, tmp_path):
        """RED: si el servicio de sincronización falla, devuelve None."""
        entity = type("Movie", (), {"path": "movies/dune.mkv", "id": "m-1"})()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path="/tmp/cache/sub.vtt", should_sync=False)
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(uow, storage, subtitle_service, cache_dir=str(tmp_path))
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result is None

    def test_episodio_usa_serie_repo(self, tmp_path):
        """RED: para episodios usa uow.series.get_episode_by_id."""
        entity = type("Episode", (), {
            "path": "series/s1/s01e01.mkv",
            "id": "e-1",
            "imdb_id": "tt999",
            "title": "S1E1",
            "year": 2020,
        })()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/series/s1/s01e01.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path="/tmp/cache/sub_es.vtt")
        uow = type("UoW", (), {"series": FakeSerieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(uow, storage, subtitle_service, cache_dir=str(tmp_path))
        result = use_case.execute(MediaType.EPISODE.value, "e-1", "es")

        assert result is not None
        assert result.endswith(".vtt")

    def test_pasa_metadatos_del_catalogo_a_subtitle_service(self, tmp_path):
        """RED: pasa imdb_id/title/año para búsqueda precisa."""
        entity = type("Movie", (), {
            "path": "movies/the_burrowers.mkv",
            "id": "m-1",
            "imdb_id": "tt1234567",
            "title": "The Burrowers",
            "year": 2008,
        })()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/the_burrowers.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path="/tmp/cache/sub.vtt")
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(uow, storage, subtitle_service, cache_dir=str(tmp_path))
        use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        _, _, _, imdb_id, title, year = subtitle_service.calls[0]
        assert imdb_id == "tt1234567"
        assert title == "The Burrowers"
        assert year == 2008

    def test_guarda_vtt_sincronizado_con_nombre_sub_no_sub_sync(self, tmp_path):
        """RED: el VTT sincronizado se guarda como sub_* (no sub_sync_*) para que
        ChainedSubtitleService paso 0 lo encuentre al servir GET /subtitles."""
        entity = type("Movie", (), {
            "path": "movies/dune.mkv",
            "id": "m-1",
            "imdb_id": "tt123",
            "title": "Dune",
            "year": 2021,
        })()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService(vtt_path="/tmp/cache/sub_abcd_es.vtt")
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(uow, storage, subtitle_service, cache_dir=str(tmp_path))
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result is not None
        filename = os.path.basename(result)
        assert not filename.startswith("sub_sync_"), f"Nombre incorrecto: {filename}"
        assert filename.startswith("sub_")
        assert filename.endswith("_es.vtt")

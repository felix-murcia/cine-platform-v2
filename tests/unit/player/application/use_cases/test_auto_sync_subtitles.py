"""Tests TDD - AutoSyncSubtitlesUseCase (descarga y sincroniza subtítulos automáticamente)."""
import os

import pytest

from src.player.application.use_cases.auto_sync_subtitles import AutoSyncSubtitlesUseCase
from src.player.domain.models import MediaType
from src.shared.adapters.local_file_system import LocalFileSystem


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
    """Simula descarga de subtítulo raw. Lanza excepción si should_fail."""
    def __init__(self, should_download_raw=True):
        self._should_download_raw = should_download_raw
        self.download_raw_calls = []
        self.get_or_extract_calls = []

    def get_or_extract(self, file_path, language, cache_dir, imdb_id=None, title=None, year=None):
        self.get_or_extract_calls.append((file_path, language, cache_dir, imdb_id, title, year))
        return None

    def download_raw_subtitle(self, file_path, lang_code, output_path, imdb_id=None):
        self.download_raw_calls.append((file_path, lang_code, output_path, imdb_id))
        if not self._should_download_raw:
            raise RuntimeError("No se pudo descargar subtítulo raw de OpenSubtitles")
        import os
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("1\n00:00:01,000 --> 00:00:05,000\nSincronizado automáticamente\n")
        return True


class FakeSyncService:
    """Simula sincronización con alass-cli/ffsubsync. Lanza excepción si should_fail."""
    def __init__(self, should_sync=True, output_path=None):
        self._should_sync = should_sync
        self._output_path = output_path
        self.sync_calls = []

    def sync_subtitle(self, subtitle_path, output_path, video_path=None):
        self.sync_calls.append((subtitle_path, output_path, video_path))
        if not self._should_sync:
            raise RuntimeError("alass-cli y ffsubsync fallaron al sincronizar")
        import os
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n00:00:01.000 --> 00:00:05.000\nSincronizado automáticamente\n")
        return self._output_path or output_path


class FakeMediaFile:
    def __init__(self, path, size=1024, mime_type="video/mp4"):
        self.path = path
        self.size = size
        self.mime_type = mime_type


class TestAutoSyncSubtitlesUseCase:
    """AutoSyncSubtitlesUseCase - descarga y sincroniza subtítulos de un medio."""

    def test_sincroniza_subtitulo_para_pelicula(self, tmp_path):
        """RED: descarga SRT raw, sincroniza con alass y guarda VTT en caché."""
        entity = type("Movie", (), {
            "path": "movies/dune.mkv",
            "id": "m-1",
            "imdb_id": "tt123",
            "title": "Dune",
            "year": 2021,
        })()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService()
        sync_service = FakeSyncService()
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(
            uow, storage, subtitle_service, sync_service, cache_dir=str(tmp_path), files=LocalFileSystem())
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result is not None
        assert result.endswith(".vtt")
        # Se descargó SRT raw primero
        assert len(subtitle_service.download_raw_calls) == 1
        # Se pasó el imdb_id al download
        _, _, _, imdb_id = subtitle_service.download_raw_calls[0]
        assert imdb_id == "tt123"
        # Se sincronizó con alass/ffsubsync
        assert len(sync_service.sync_calls) == 1
        # El SRT raw se limpió después
        raw_path = subtitle_service.download_raw_calls[0][2]
        assert not os.path.exists(raw_path), f"SRT raw no fue limpiado: {raw_path}"

    def test_devuelve_error_si_no_se_puede_descargar_raw(self, tmp_path):
        """RED: si no se puede descargar SRT raw, se propaga la excepción."""
        entity = type("Movie", (), {"path": "movies/dune.mkv", "id": "m-1"})()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService(should_download_raw=False)
        sync_service = FakeSyncService()
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(
            uow, storage, subtitle_service, sync_service, cache_dir=str(tmp_path), files=LocalFileSystem())

        with pytest.raises(RuntimeError, match="No se pudo descargar subtítulo raw"):
            use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        # No se intentó sincronizar porque falló la descarga
        assert len(sync_service.sync_calls) == 0

    def test_propaga_excepcion_si_no_se_puede_sincronizar(self, tmp_path):
        """RED: si el servicio de sincronización falla, se propaga la excepción."""
        entity = type("Movie", (), {"path": "movies/dune.mkv", "id": "m-1"})()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/dune.mkv"))
        subtitle_service = FakeSubtitleService()
        sync_service = FakeSyncService(should_sync=False)
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(
            uow, storage, subtitle_service, sync_service, cache_dir=str(tmp_path), files=LocalFileSystem())

        with pytest.raises(RuntimeError, match="alass-cli y ffsubsync fallaron"):
            use_case.execute(MediaType.MOVIE.value, "m-1", "es")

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
        subtitle_service = FakeSubtitleService()
        sync_service = FakeSyncService()
        uow = type("UoW", (), {"series": FakeSerieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(
            uow, storage, subtitle_service, sync_service, cache_dir=str(tmp_path), files=LocalFileSystem())
        result = use_case.execute(MediaType.EPISODE.value, "e-1", "es")

        assert result is not None
        assert result.endswith(".vtt")

    def test_llama_download_raw_subtitle_con_path_e_idioma(self, tmp_path):
        """RED: llama a download_raw_subtitle con el path del archivo y el idioma."""
        entity = type("Movie", (), {
            "path": "movies/the_burrowers.mkv",
            "id": "m-1",
            "imdb_id": "tt1234567",
            "title": "The Burrowers",
            "year": 2008,
        })()
        storage = FakeStorage(media_file=FakeMediaFile(path="/media/movies/the_burrowers.mkv"))
        subtitle_service = FakeSubtitleService()
        sync_service = FakeSyncService()
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(
            uow, storage, subtitle_service, sync_service, cache_dir=str(tmp_path), files=LocalFileSystem())
        use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert len(subtitle_service.download_raw_calls) == 1
        file_path, lang_code, output_path, imdb_id = subtitle_service.download_raw_calls[0]
        assert file_path == "/media/movies/the_burrowers.mkv"
        assert lang_code == "es"
        assert output_path.endswith(".raw.srt")
        assert imdb_id == "tt1234567"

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
        subtitle_service = FakeSubtitleService()
        sync_service = FakeSyncService()
        uow = type("UoW", (), {"movies": FakeMovieReader(entity)})()

        use_case = AutoSyncSubtitlesUseCase(
            uow, storage, subtitle_service, sync_service, cache_dir=str(tmp_path), files=LocalFileSystem())
        result = use_case.execute(MediaType.MOVIE.value, "m-1", "es")

        assert result is not None
        filename = os.path.basename(result)
        assert not filename.startswith("sub_sync_"), f"Nombre incorrecto: {filename}"
        assert filename.startswith("sub_")
        assert filename.endswith("_es.synced.vtt")

    def test_requiere_media_type_y_media_id(self, tmp_path):
        """RED: si falta media_type o media_id, lanza ValueError."""
        subtitle_service = FakeSubtitleService()
        sync_service = FakeSyncService()
        uow = type("UoW", (), {})()
        storage = FakeStorage()

        use_case = AutoSyncSubtitlesUseCase(
            uow, storage, subtitle_service, sync_service, cache_dir=str(tmp_path), files=LocalFileSystem())

        with pytest.raises(ValueError, match="media_type y media_id son requeridos"):
            use_case.execute("", "m-1", "es")

        with pytest.raises(ValueError, match="media_type y media_id son requeridos"):
            use_case.execute("movie", "", "es")

"""Tests TDD - ChainedSubtitleService (encadena FFmpeg → OpenSubtitles)."""
import hashlib
import os
import pytest

from adapters.outgoing.services.subtitles.chained_subtitle_service import (
    ChainedSubtitleService,
)
from src.player.domain.ports.out.services.subtitle_service import SubtitleTrack


class FakeSubtitleService:
    def __init__(self, tracks=None, vtt_path=None, should_fail=False):
        self._tracks = tracks or []
        self._vtt_path = vtt_path
        self._should_fail = should_fail
        self.calls = []
        self.download_raw_calls = []

    def list_tracks(self, file_path):
        self.calls.append(("list_tracks", file_path))
        return self._tracks

    def extract_to_vtt(self, file_path, track_index, output_path):
        self.calls.append(("extract_to_vtt", file_path, track_index, output_path))
        return not self._should_fail

    def get_or_extract(self, file_path, language, cache_dir, imdb_id=None, title=None, year=None):
        self.calls.append(("get_or_extract", file_path, language, cache_dir, imdb_id, title, year))
        return self._vtt_path

    def download_raw_subtitle(self, file_path, lang_code, output_path, imdb_id=None):
        self.download_raw_calls.append((file_path, lang_code, output_path, imdb_id))
        if self._should_fail:
            raise RuntimeError("OpenSubtitles falló al descargar subtítulo raw")
        import os
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("1\n00:00:01,000 --> 00:00:05,000\nTest\n")
        return True


class TestChainedSubtitleService:
    """ChainedSubtitleService - FFmpeg primero, OpenSubtitles como fallback."""

    def test_get_or_extract_usando_ffmpeg_si_tiene_pista(self):
        """RED: get_or_extract devuelve el VTT de FFmpeg si encuentra pista."""
        ffmpeg = FakeSubtitleService(vtt_path="/tmp/cache/sub_abcd_spa.vtt")
        opensubtitles = FakeSubtitleService()
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        result = service.get_or_extract("/media/movie.mkv", "es", "/tmp/cache")

        assert result == "/tmp/cache/sub_abcd_spa.vtt"
        assert len(opensubtitles.calls) == 0

    def test_get_or_extract_fallback_a_opensubtitles_si_ffmpeg_no_tiene(self):
        """RED: si FFmpeg no devuelve VTT, se consulta OpenSubtitles."""
        ffmpeg = FakeSubtitleService(vtt_path=None)
        opensubtitles = FakeSubtitleService(vtt_path="/tmp/cache/sub_os_es.vtt")
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        result = service.get_or_extract("/media/movie.mkv", "es", "/tmp/cache")

        assert result == "/tmp/cache/sub_os_es.vtt"
        assert len(opensubtitles.calls) == 1

    def test_get_or_extract_devuelve_none_si_nadie_tiene(self):
        """RED: si ninguno devuelve VTT, devuelve None."""
        ffmpeg = FakeSubtitleService(vtt_path=None)
        opensubtitles = FakeSubtitleService(vtt_path=None)
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        result = service.get_or_extract("/media/movie.mkv", "es", "/tmp/cache")

        assert result is None

    def test_list_tracks_delega_a_ffmpeg(self):
        """RED: list_tracks delega a FFmpeg."""
        ffmpeg = FakeSubtitleService(tracks=[SubtitleTrack(1, "spa", "Español", "subrip")])
        opensubtitles = FakeSubtitleService()
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        tracks = service.list_tracks("/media/movie.mkv")

        assert len(tracks) == 1
        assert tracks[0].language == "spa"

    def test_extract_to_vtt_delega_a_ffmpeg(self):
        """RED: extract_to_vtt delega a FFmpeg."""
        ffmpeg = FakeSubtitleService()
        opensubtitles = FakeSubtitleService()
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        result = service.extract_to_vtt("/media/movie.mkv", 1, "/tmp/out.vtt")

        assert result is True
        assert ffmpeg.calls[0][0] == "extract_to_vtt"

    def test_get_or_extract_paso0_cache_sincronizado_tiene_prioridad(self, tmp_path):
        """RED: si existe un VTT sincronizado en caché, se sirve antes que FFmpeg/OpenSubtitles."""
        cache_dir = str(tmp_path / "cache")
        os.makedirs(cache_dir, exist_ok=True)

        cache_key = hashlib.md5("/media/movie.mkv".encode()).hexdigest()[:12]
        synced_path = os.path.join(cache_dir, f"sub_{cache_key}_es.vtt")
        with open(synced_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n00:00:01.000 --> 00:00:05.000\nSincronizado automáticamente\n")

        ffmpeg = FakeSubtitleService(vtt_path="/tmp/cache/sub_abcd_spa.vtt")
        opensubtitles = FakeSubtitleService(vtt_path="/tmp/cache/sub_os_es.vtt")
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        result = service.get_or_extract("/media/movie.mkv", "es", cache_dir)

        assert result == synced_path
        assert len(ffmpeg.calls) == 0
        assert len(opensubtitles.calls) == 0

    def test_download_raw_subtitle_delega_a_opensubtitles(self, tmp_path):
        """RED: download_raw_subtitle delega a OpenSubtitles (FFmpeg no puede)."""
        cache_dir = str(tmp_path / "cache")
        os.makedirs(cache_dir, exist_ok=True)

        ffmpeg = FakeSubtitleService()
        opensubtitles = FakeSubtitleService()
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        output_path = os.path.join(cache_dir, "sub_test_raw.srt")
        result = service.download_raw_subtitle("/media/movie.mkv", "es", output_path)

        assert result is True
        assert len(opensubtitles.download_raw_calls) == 1
        assert len(ffmpeg.download_raw_calls) == 0
        file_path, lang_code, out_path, imdb_id = opensubtitles.download_raw_calls[0]
        assert file_path == "/media/movie.mkv"
        assert lang_code == "es"
        assert out_path == output_path
        assert imdb_id is None

    def test_download_raw_subtitle_pasa_imdb_id_a_opensubtitles(self, tmp_path):
        """RED: download_raw_subtitle pasa imdb_id a OpenSubtitles."""
        cache_dir = str(tmp_path / "cache")
        os.makedirs(cache_dir, exist_ok=True)

        ffmpeg = FakeSubtitleService()
        opensubtitles = FakeSubtitleService()
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        output_path = os.path.join(cache_dir, "sub_test_raw.srt")
        service.download_raw_subtitle(
            "/media/movie.mkv", "es", output_path,
            imdb_id="tt1234567",
        )

        assert len(opensubtitles.download_raw_calls) == 1
        _, _, _, imdb_id = opensubtitles.download_raw_calls[0]
        assert imdb_id == "tt1234567"

    def test_download_raw_subtitle_propaga_excepcion_si_opensubtitles_falla(self, tmp_path):
        """RED: si OpenSubtitles falla, se propaga la excepción (no hay silencios)."""
        cache_dir = str(tmp_path / "cache")
        os.makedirs(cache_dir, exist_ok=True)

        ffmpeg = FakeSubtitleService()
        opensubtitles = FakeSubtitleService(should_fail=True)
        service = ChainedSubtitleService(ffmpeg_extractor=ffmpeg, opensubtitles=opensubtitles)

        output_path = os.path.join(cache_dir, "sub_test_raw.srt")

        with pytest.raises(RuntimeError, match="OpenSubtitles falló"):
            service.download_raw_subtitle("/media/movie.mkv", "es", output_path)

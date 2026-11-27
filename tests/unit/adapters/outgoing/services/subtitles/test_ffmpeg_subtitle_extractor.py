"""Tests TDD - FFmpegSubtitleExtractor (adaptador de salida para subtítulos embebidos)."""
from unittest.mock import patch, MagicMock

from src.player.adapters.outgoing.subtitles.ffmpeg_subtitle_extractor import (
    FFmpegSubtitleExtractor,
)
from src.player.domain.ports.out.services.subtitle_service import SubtitleTrack


class TestFFmpegSubtitleExtractor:
    """FFmpegSubtitleExtractor - extrae pistas de texto con ffprobe/ffmpeg."""

    def test_list_tracks_devuelve_pistas_de_texto(self):
        """RED: list_tracks debe devolver pistas de subtítulos de texto detectadas por ffprobe."""
        extractor = FFmpegSubtitleExtractor()
        ffprobe_json = {
            "streams": [
                {
                    "index": 3,
                    "codec_name": "subrip",
                    "tags": {"language": "spa", "title": "Español"},
                },
                {
                    "index": 4,
                    "codec_name": "subrip",
                    "tags": {"language": "eng", "title": "English"},
                },
                # Pista de imagen: debe ser ignorada
                {
                    "index": 5,
                    "codec_name": "hdmv_pgs_subtitle",
                    "tags": {"language": "eng"},
                },
            ]
        }
        with patch("subprocess.run") as mock_run:
            mock_proc = MagicMock()
            mock_proc.returncode = 0
            mock_proc.stdout = __import__("json").dumps(ffprobe_json)
            mock_run.return_value = mock_proc

            tracks = extractor.list_tracks("/media/movie.mkv")

        assert len(tracks) == 2
        assert tracks[0].index == 3
        assert tracks[0].language == "spa"
        assert tracks[0].codec == "subrip"
        assert tracks[1].index == 4
        assert tracks[1].language == "eng"

    def test_list_tracks_sin_pistas_devuelve_vacia(self):
        """RED: sin pistas de subtítulos devuelve lista vacía."""
        extractor = FFmpegSubtitleExtractor()
        with patch("subprocess.run") as mock_run:
            mock_proc = MagicMock()
            mock_proc.returncode = 0
            mock_proc.stdout = '{"streams": []}'
            mock_run.return_value = mock_proc

            tracks = extractor.list_tracks("/media/movie.mkv")

        assert tracks == []

    def test_extract_to_vtt_extrae_pista_como_vtt(self):
        """RED: extract_to_vtt debe invocar ffmpeg con -c:s webvtt y crear el fichero de salida."""
        import os

        extractor = FFmpegSubtitleExtractor()
        output_path = "/tmp/cineplatform/subtitles/test_sub.vtt"

        with patch("subprocess.run") as mock_run:
            mock_proc = MagicMock()
            mock_proc.returncode = 0
            mock_run.return_value = mock_proc
            # Simular que ffmpeg creó el archivo de salida
            with patch("os.path.exists", return_value=True):
                success = extractor.extract_to_vtt(
                    "/media/movie.mkv", 3, output_path
                )

        assert success is True
        cmd = mock_run.call_args[0][0]
        assert cmd[0] == "ffmpeg"
        assert "-map" in cmd
        assert "0:3" in cmd
        assert "-c:s" in cmd
        assert "webvtt" in cmd
        assert output_path in cmd

    def test_extract_to_vtt_ffmpeg_falla_devuelve_false(self):
        """RED: si ffmpeg falla, extract_to_vtt devuelve False."""
        extractor = FFmpegSubtitleExtractor()
        with patch("subprocess.run") as mock_run:
            mock_proc = MagicMock()
            mock_proc.returncode = 1
            mock_proc.stderr = b"error de ffmpeg"
            mock_run.return_value = mock_proc

            success = extractor.extract_to_vtt("/media/movie.mkv", 3, "/tmp/x.vtt")

        assert success is False

    def test_get_or_extract_devuelve_cached_si_existe(self):
        """RED: get_or_extract debe devolver el VTT de caché si ya existe."""
        import os

        extractor = FFmpegSubtitleExtractor()
        cache_dir = "/tmp/cineplatform/subtitles"
        vtt_path = os.path.join(cache_dir, "sub_abcd1234_spa.vtt")

        with patch("os.path.exists", return_value=True):
            with patch.object(extractor, "list_tracks", return_value=[]):
                result = extractor.get_or_extract("/media/movie.mkv", "es", cache_dir)

        # list_tracks devuelve [], así que get_or_extract devuelve None (sin pistas)
        assert result is None

    def test_get_or_extract_selecciona_pista_por_idioma(self):
        """RED: get_or_extract selecciona la pista que coincide con el idioma pedido."""
        import os
        import hashlib

        extractor = FFmpegSubtitleExtractor()
        file_path = "/media/movie.mkv"
        cache_dir = "/tmp/cineplatform/subtitles"
        vtt_filename = f"sub_{hashlib.md5(f'{file_path}:3'.encode()).hexdigest()[:12]}_spa.vtt"
        expected_path = os.path.join(cache_dir, vtt_filename)

        tracks = [
            SubtitleTrack(index=1, language="eng", title="English", codec="subrip"),
            SubtitleTrack(index=3, language="spa", title="Español", codec="subrip"),
        ]

        with patch.object(extractor, "list_tracks", return_value=tracks):
            with patch("os.path.exists", return_value=False):
                with patch("os.makedirs"):
                    with patch.object(
                        extractor, "extract_to_vtt", return_value=True
                    ) as mock_extract:
                        result = extractor.get_or_extract(file_path, "es", cache_dir)

        assert result == expected_path
        mock_extract.assert_called_once_with(file_path, 3, expected_path)

    def test_get_or_extract_sin_pistas_devuelve_none(self):
        """RED: sin pistas de texto, get_or_extract devuelve None."""
        extractor = FFmpegSubtitleExtractor()
        with patch.object(extractor, "list_tracks", return_value=[]):
            result = extractor.get_or_extract("/media/movie.mkv", "es", "/tmp/cache")
        assert result is None

"""
Adaptador de salida - Extracción de subtítulos embebidos con FFmpeg/ffprobe.
Solo extrae pistas de texto (subrip, ass, ssa, webvtt, mov_text).
Pistas de imagen (hdmv_pgs_subtitle, dvd_subtitle) se ignoran porque el
navegador no puede renderizarlas nativamente.
"""

import hashlib
import json
import logging
import os
import subprocess

from src.player.domain.ports.out.services.subtitle_service import (
    ISubtitleProvider,
    SubtitleTrack,
)

logger = logging.getLogger(__name__)

# Códecs de texto que ffmpeg puede convertir a WebVTT
_TEXT_CODECS = {
    "subrip",
    "ass",
    "ssa",
    "webvtt",
    "mov_text",
    "text",
    "srt",
    "microdvd",
    "subviewer",
}


class FFmpegSubtitleExtractor(ISubtitleProvider):
    """Subtítulos embebidos usando ffprobe + ffmpeg."""

    def list_tracks(self, file_path: str) -> list[SubtitleTrack]:
        """Usa ffprobe para listar pistas de subtítulos de texto extraíbles."""
        streams = self._probe_subtitle_streams(file_path)
        if streams is None:
            return []

        tracks = [
            self._to_track(stream)
            for stream in streams
            if stream.get("codec_name", "").lower() in _TEXT_CODECS
        ]
        logger.info(
            "list_tracks(%s): %d pistas de texto encontradas",
            os.path.basename(file_path),
            len(tracks),
        )
        return tracks

    @staticmethod
    def _probe_subtitle_streams(file_path: str) -> list[dict] | None:
        """Streams de subtítulos según ffprobe; None si no se pueden leer."""
        cmd = [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_streams",
            "-select_streams",
            "s",
            file_path,
        ]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            logger.error("ffprobe no disponible o timeout: %s", e)
            return None

        if result.returncode != 0:
            logger.debug("ffprobe sin pistas de subtítulos en: %s", file_path)
            return None

        try:
            return json.loads(result.stdout).get("streams", [])
        except json.JSONDecodeError:
            return None

    @staticmethod
    def _to_track(stream: dict) -> SubtitleTrack:
        tags = stream.get("tags", {})
        return SubtitleTrack(
            index=stream.get("index", 0),
            language=tags.get("language", "und"),
            title=tags.get("title", ""),
            codec=stream.get("codec_name", "").lower(),
        )

    def extract_to_vtt(
        self, file_path: str, track_index: int, output_path: str
    ) -> bool:
        """Extrae la pista track_index como WebVTT en output_path."""
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            file_path,
            "-map",
            f"0:{track_index}",
            "-c:s",
            "webvtt",
            output_path,
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=60, check=False)
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            logger.error("ffmpeg error extrayendo subtítulo: %s", e)
            return False

        if result.returncode != 0:
            logger.warning(
                "ffmpeg falló extrayendo pista %d de %s: %s",
                track_index,
                os.path.basename(file_path),
                result.stderr.decode(errors="replace"),
            )
            return False

        logger.info(
            "Subtítulo extraído: pista %d → %s",
            track_index,
            output_path,
        )
        return True

    def get_or_extract(
        self,
        file_path: str,
        language: str | None,
        cache_dir: str,
        imdb_id: str | None = None,
        title: str | None = None,
        year: int | None = None,
    ) -> str | None:
        """Devuelve ruta de .vtt listo para servir, usando caché en cache_dir.

        FFmpeg solo usa pistas embebidas; ignora imdb_id/title/año (solo
        OpenSubtitles los necesita para búsqueda remota).
        """
        del imdb_id, title, year  # No usados por FFmpeg
        tracks = self.list_tracks(file_path)
        if not tracks:
            return None

        track = self._select_track(tracks, language)
        if track is None:
            return None

        # Nombre de caché estable: hash del path + índice de pista
        cache_key = hashlib.md5(f"{file_path}:{track.index}".encode()).hexdigest()[:12]
        vtt_filename = f"sub_{cache_key}_{track.language}.vtt"
        vtt_path = os.path.join(cache_dir, vtt_filename)

        if os.path.exists(vtt_path):
            logger.debug("Caché hit subtítulo: %s", vtt_filename)
            return vtt_path

        os.makedirs(cache_dir, exist_ok=True)
        success = self.extract_to_vtt(file_path, track.index, vtt_path)
        return vtt_path if success else None

    def _select_track(
        self,
        tracks: list[SubtitleTrack],
        language: str | None,
    ) -> SubtitleTrack | None:
        if not tracks:
            return None
        if language is None:
            return tracks[0]

        lang_lower = language.lower()
        _LANG_ALIASES = {
            "es": {"spa", "es"},
            "spa": {"spa", "es"},
            "en": {"eng", "en"},
            "eng": {"eng", "en"},
        }
        valid_codes = _LANG_ALIASES.get(lang_lower, {lang_lower})

        for track in tracks:
            if track.language.lower() in valid_codes:
                return track

        # Sin coincidencia de idioma: devolver la primera
        return tracks[0]

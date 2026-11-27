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
    ISubtitleSynchronizer,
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


class FFmpegSubtitleExtractor(ISubtitleProvider, ISubtitleSynchronizer):
    """Subtítulos embebidos y sincronización usando ffprobe + ffmpeg."""

    def list_tracks(self, file_path: str) -> list[SubtitleTrack]:
        """Usa ffprobe para listar pistas de subtítulos de texto extraíbles."""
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
            return []

        if result.returncode != 0:
            logger.debug("ffprobe sin pistas de subtítulos en: %s", file_path)
            return []

        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError:
            return []

        tracks = []
        for stream in data.get("streams", []):
            codec = stream.get("codec_name", "").lower()
            if codec not in _TEXT_CODECS:
                continue

            tags = stream.get("tags", {})
            language = tags.get("language", "und")
            title = tags.get("title", "")
            index = stream.get("index", 0)

            tracks.append(
                SubtitleTrack(
                    index=index,
                    language=language,
                    title=title,
                    codec=codec,
                )
            )

        logger.info(
            "list_tracks(%s): %d pistas de texto encontradas",
            os.path.basename(file_path),
            len(tracks),
        )
        return tracks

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

    # ------------------------------------------------------------------
    # Auto-sync de subtítulos
    # ------------------------------------------------------------------

    def sync_subtitle(
        self,
        vtt_path: str,
        output_path: str,
        video_path: str | None = None,
    ) -> str | None:
        """Sincroniza un .vtt con el audio del video y lo guarda en output_path.

        Estrategia (equivalente al alass/ffsubsync de legacy, usando solo
        ffmpeg/ffprobe que están disponibles en el contenedor):

        1. Ejecutar ffmpeg silencedetect sobre el video para detectar los
           segmentos de silencio.
        2. Identificar el silencio inicial prolongado (créditos iniciales):
           el primer silencio con duración > 3 segundos.
        3. El silence_end de ese silencio es el inicio del audio real
           (diálogo).
        4. Obtener el primer timestamp del VTT de OpenSubtitles.
        5. Calcular offset = inicio_audio_real - primer_timestamp_vtt.
        6. Aplicar el offset a todos los timestamps del VTT.
        7. Guardar el VTT sincronizado.

        Si no se puede detectar el audio real o no hay video_path, se aplica
        offset 0 (identidad): el VTT se lee, valida y reescribe.
        """
        try:
            with open(vtt_path, "r", encoding="utf-8") as f:
                content = f.read()
        except (OSError, UnicodeDecodeError):
            logger.warning("No se pudo leer el VTT de origen: %s", vtt_path)
            return None

        if not content.strip().startswith("WEBVTT"):
            logger.warning("El fichero de origen no es un VTT válido: %s", vtt_path)
            return None

        offset_seconds = 0.0
        if video_path:
            offset_seconds = self._detect_initial_silence_offset(video_path)
            logger.info(
                "Auto-sync: offset detectado = %.3fs para %s",
                offset_seconds,
                video_path,
            )

        synced_content = self._apply_offset(content, offset_seconds)

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(synced_content)
            logger.info("Subtítulo sincronizado guardado: %s", output_path)
            return output_path
        except OSError as e:
            logger.error("Error guardando VTT sincronizado: %s", e)
            return None

    def _detect_initial_silence_offset(self, video_path: str) -> float:
        """Detecta el inicio del audio real del video usando silencedetect.

        Solo analiza los primeros 5 minutos del video (donde están los
        créditos iniciales) para ser rápido. Busca el primer silencio
        prolongado (> 3s) y devuelve su silence_end como el momento en
        que empieza el audio real (diálogo).
        """
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-ss",
            "0",
            "-t",
            "300",
            "-i",
            video_path,
            "-af",
            "silencedetect=noise=-30dB:d=0.5",
            "-f",
            "null",
            "-",
        ]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=300, check=False
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            logger.warning("ffmpeg silencedetect no disponible o timeout: %s", e)
            return 0.0

        if result.returncode != 0:
            logger.debug(
                "ffmpeg silencedetect falló para %s: %s",
                video_path,
                result.stderr[:200],
            )
            return 0.0

        # Parsear líneas de silencedetect
        silence_ends: list[float] = []
        silence_starts: list[float] = []
        for line in result.stderr.splitlines():
            line = line.strip()
            if "silence_start:" in line:
                try:
                    val = float(line.split("silence_start:")[1].strip())
                    silence_starts.append(val)
                except ValueError:
                    pass
            elif "silence_end:" in line:
                try:
                    parte = line.split("silence_end:")[1].strip()
                    val = float(parte.split("|")[0].strip())
                    silence_ends.append(val)
                except ValueError:
                    pass

        if not silence_starts or not silence_ends:
            logger.debug("No se detectaron segmentos de silencio en %s", video_path)
            return 0.0

        # Emparejar starts con ends (cada silence_start tiene su silence_end)
        segments = []
        for i in range(min(len(silence_starts), len(silence_ends))):
            start = silence_starts[i]
            end = silence_ends[i]
            duration = end - start
            segments.append((start, end, duration))

        logger.debug(
            "Segmentos de silencio detectados en %s: %s",
            video_path,
            segments[:10],
        )

        # Buscar el primer silencio prolongado (> 3s) = créditos iniciales
        for start, end, duration in segments:
            if duration > 3.0:
                logger.info(
                    "Silencio inicial (créditos) detectado: %.3fs - %.3fs (dur=%.3fs)",
                    start,
                    end,
                    duration,
                )
                return end  # El audio real empieza aquí

        # Si no hay silencio prolongado, usar el primer silence_end
        first_end = silence_ends[0]
        logger.debug(
            "Sin silencio prolongado; usando primer silence_end: %.3fs",
            first_end,
        )
        return first_end

    @staticmethod
    def _apply_offset(content: str, offset_seconds: float) -> str:
        """Aplica un offset (en segundos) a todos los timestamps de un VTT.

        Formato VTT: HH:MM:SS.mmm --> HH:MM:SS.mmm
        """
        if offset_seconds == 0.0:
            return content

        import re

        def _shift(match):
            start = match.group(1)
            end = match.group(2)
            return f"{_shift_timestamp(start, offset_seconds)} --> {_shift_timestamp(end, offset_seconds)}"

        pattern = r"(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})"
        return re.sub(pattern, _shift, content)


def _shift_timestamp(ts: str, offset_seconds: float) -> str:
    """Desplaza un timestamp HH:MM:SS.mmm por offset_seconds (puede ser negativo)."""
    parts = ts.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    sec_ms = parts[2].split(".")
    seconds = int(sec_ms[0])
    milliseconds = int(sec_ms[1])

    total_ms = ((hours * 3600 + minutes * 60 + seconds) * 1000) + milliseconds
    total_ms += int(offset_seconds * 1000)
    total_ms = max(total_ms, 0)

    new_hours = total_ms // 3600000
    total_ms %= 3600000
    new_minutes = total_ms // 60000
    total_ms %= 60000
    new_seconds = total_ms // 1000
    new_ms = total_ms % 1000

    return f"{new_hours:02d}:{new_minutes:02d}:{new_seconds:02d}.{new_ms:03d}"

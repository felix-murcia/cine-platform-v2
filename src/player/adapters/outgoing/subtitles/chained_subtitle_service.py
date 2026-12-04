"""
Servicio encadenado de subtítulos.
Estrategia:
  0. Caché sincronizado previo (auto-sync) — prioridad máxima.
  1. Pista embebida en el archivo (FFmpeg, sin coste de red).
  2. OpenSubtitles (API) como fallback.
"""

import hashlib
import logging
import os

from src.player.domain.ports.out.services.subtitle_service import (
    ISubtitleProvider,
    ISubtitleSource,
)

logger = logging.getLogger(__name__)


class ChainedSubtitleService(ISubtitleSource):
    """
    Encadena FFmpegSubtitleExtractor → OpenSubtitlesAdapter.
    El primero que devuelva un .vtt gana; el resto no se consulta.
    """

    def __init__(
        self,
        ffmpeg_extractor: ISubtitleProvider,
        opensubtitles: ISubtitleSource,
    ):
        self._ffmpeg = ffmpeg_extractor
        self._opensubtitles = opensubtitles

    def get_or_extract(
        self,
        file_path: str,
        language: str | None,
        cache_dir: str,
        imdb_id: str | None = None,
        title: str | None = None,
        year: int | None = None,
    ) -> str | None:
        lang_code = language or "es"

        # 0. Caché sincronizado previo (auto-sync) — prioridad máxima.
        #    Si ya existe un VTT sincronizado, servirlo directamente sin
        #    volver a pasar por FFmpeg ni OpenSubtitles.
        cache_key = hashlib.md5(file_path.encode()).hexdigest()[:12]
        synced_vtt_path = os.path.join(
            cache_dir, f"sub_{cache_key}_{lang_code}.synced.vtt"
        )
        if os.path.exists(synced_vtt_path):
            logger.info(
                "Subtítulo servido desde caché sincronizado (auto-sync): %s",
                synced_vtt_path,
            )
            return synced_vtt_path

        # 1. Pista embebida en el archivo (FFmpeg, sin coste de red)
        vtt = self._ffmpeg.get_or_extract(
            file_path,
            lang_code,
            cache_dir,
            imdb_id=imdb_id,
            title=title,
            year=year,
        )
        if vtt:
            logger.info("Subtítulo servido desde pista embebida: %s", vtt)
            return vtt

        # 2. OpenSubtitles (API, usado como fallback)
        vtt = self._opensubtitles.get_or_extract(
            file_path,
            lang_code,
            cache_dir,
            imdb_id=imdb_id,
            title=title,
            year=year,
        )
        if vtt:
            logger.info("Subtítulo servido desde OpenSubtitles: %s", vtt)
            return vtt

        logger.info("Sin subtítulos en %s disponibles para: %s", lang_code, file_path)
        return None

    def download_raw_subtitle(
        self,
        file_path: str,
        lang_code: str,
        output_path: str,
        imdb_id: str | None = None,
    ) -> bool:
        """Descarga subtítulo raw delegando a OpenSubtitles (FFmpeg no puede).
        Propaga excepciones si falla (no hay silencios).
        """
        return self._opensubtitles.download_raw_subtitle(
            file_path, lang_code, output_path, imdb_id=imdb_id
        )

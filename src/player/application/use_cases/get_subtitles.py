"""Caso de uso US-0XX: Obtener subtítulos reales (FFmpeg embebido o OpenSubtitles)."""

import os
from typing import Optional

from src.player.application.dtos import StreamSource  # noqa: F401  (reutilizado por consistencia)
from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import IMediaStorage
from src.player.domain.ports.out.services.subtitle_service import ISubtitleService


class GetSubtitlesUseCase:
    """
    Resuelve la ruta de un fichero WebVTT listo para servir para un medio.

    Estrategia (encadenada):
      1. Pista de subtítulos embebida en el archivo (ffmpeg) — sin coste de red.
      2. OpenSubtitles API — descarga real, como fallback.

    Devuelve None si no hay subtítulos disponibles (el endpoint responde 404,
    nunca inventa un VTT vacío).
    """

    def __init__(
        self,
        uow,
        storage: IMediaStorage,
        subtitle_service: ISubtitleService,
        cache_dir: str,
    ):
        self._uow = uow
        self._storage = storage
        self._subtitle_service = subtitle_service
        self._cache_dir = cache_dir

    def execute(
        self,
        media_type: str,
        media_id: str,
        language: Optional[str] = "es",
    ) -> Optional[str]:
        """
        Obtiene la ruta del .vtt para el medio indicado.

        Args:
            media_type: 'movie' o 'episode'.
            media_id: UUID del medio.
            language: código ISO 639 (por defecto 'es').

        Returns:
            Ruta absoluta al fichero .vtt, o None si no hay subtítulos.
        """
        media_type = (media_type or "").strip()
        media_id = (media_id or "").strip()
        if not media_type or not media_id:
            return None

        # Obtener entidad del catálogo y su ruta de archivo
        entity = self._get_entity(media_type, media_id)
        if entity is None:
            return None

        media_file = self._storage.resolve(entity.path)
        if media_file is None:
            return None

        # Pasar metadatos reales del catálogo para búsqueda precisa en OpenSubtitles
        imdb_id = getattr(entity, "imdb_id", None)
        title = getattr(entity, "title", None)
        year = getattr(entity, "year", None)

        vtt_path = self._subtitle_service.get_or_extract(
            media_file.path,
            language,
            self._cache_dir,
            imdb_id=imdb_id,
            title=title,
            year=year,
        )
        return vtt_path

    def _get_entity(self, media_type: str, media_id: str):
        """Obtiene la entidad (Movie o Episode) del catálogo."""
        if media_type == MediaType.MOVIE.value:
            return self._uow.movies.get_by_id(media_id)
        if media_type == MediaType.EPISODE.value:
            return self._uow.series.get_episode_by_id(media_id)
        return None

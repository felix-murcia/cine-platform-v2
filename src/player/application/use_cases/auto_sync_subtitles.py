"""Caso de uso US-0XX: Descarga y sincroniza subtítulos automáticamente (auto-sync).

Estrategia:
  1. Obtener la entidad del catálogo y su ruta de archivo.
  2. Descargar/extraer el subtítulo (.vtt) mediante el servicio encadenado
     (FFmpeg embebido → OpenSubtitles).
  3. Sincronizar el VTT (ajuste de timestamps) y guardarlo en caché.
  4. Devolver la ruta del VTT sincronizado listo para servir.

Devuelve None si no hay subtítulos disponibles o si la sincronización falla.
"""

import os
from typing import Optional

from src.player.application.dtos import StreamSource  # noqa: F401
from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import IMediaStorage
from src.player.domain.ports.out.services.subtitle_service import ISubtitleService


class AutoSyncSubtitlesUseCase:
    """Descarga y sincroniza subtítulos de un medio de forma automática."""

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
        Descarga y sincroniza los subtítulos del medio indicado.

        Returns:
            Ruta absoluta al fichero .vtt sincronizado, o None si no hay
            subtítulos disponibles o la sincronización falla.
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

        # Metadatos del catálogo para búsqueda precisa en OpenSubtitles
        imdb_id = getattr(entity, "imdb_id", None)
        title = getattr(entity, "title", None)
        year = getattr(entity, "year", None)

        # 1. Descargar/extraer el subtítulo (.vtt)
        vtt_path = self._subtitle_service.get_or_extract(
            media_file.path,
            language,
            self._cache_dir,
            imdb_id=imdb_id,
            title=title,
            year=year,
        )
        if not vtt_path:
            return None

        # 2. Sincronizar el VTT y guardar en caché.
        #    Usa la misma convención de nombre que el caché de OpenSubtitles
        #    (sub_{cache_key}_{lang}.vtt) para que ChainedSubtitleService
        #    paso 0 lo encuentre y lo sirva.
        cache_key = self._cache_key(media_file.path, language)
        synced_path = os.path.join(
            self._cache_dir, f"sub_{cache_key}_{language}.vtt"
        )

        result = self._subtitle_service.sync_subtitle(
            vtt_path,
            synced_path,
            video_path=media_file.path,
        )
        if not result:
            return None

        return result

    def _get_entity(self, media_type: str, media_id: str):
        """Obtiene la entidad (Movie o Episode) del catálogo."""
        if media_type == MediaType.MOVIE.value:
            return self._uow.movies.get_by_id(media_id)
        if media_type == MediaType.EPISODE.value:
            return self._uow.series.get_episode_by_id(media_id)
        return None

    def _cache_key(self, file_path: str, language: str) -> str:
        """Clave de caché estable basada en el path del archivo (sin idioma,
        que ya va en el sufijo del nombre de fichero). Coincide con la
        convención de ChainedSubtitleService paso 0."""
        import hashlib
        return hashlib.md5(file_path.encode()).hexdigest()[:12]

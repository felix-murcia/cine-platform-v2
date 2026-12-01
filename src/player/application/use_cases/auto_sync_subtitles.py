"""Caso de uso US-0XX: Descarga y sincroniza subtítulos automáticamente (auto-sync).

Estrategia (idéntica a legacy):
  1. Obtener la entidad del catálogo y su ruta de archivo.
  2. Descargar el subtítulo RAW (SRT) desde OpenSubtitles.
  3. Alinear estructuralmente con alass-cli (fallback ffsubsync).
  4. Convertir a WebVTT y guardar en caché.
  5. Devolver la ruta del VTT sincronizado listo para servir.

Devuelve None si no hay subtítulos disponibles o si la sincronización falla.
"""

import hashlib
import logging
import os
import threading

from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import IMediaStorage
from src.player.domain.ports.out.services.subtitle_service import (
    ISubtitleDownloader,
    ISubtitleSynchronizer,
)
from src.player.domain.ports.out.unit_of_work import MediaUnitOfWork
from src.shared.exceptions import NotFoundException, ValidationException
from src.shared.kernel.files import IFileSystem

logger = logging.getLogger(__name__)

# Un cerrojo por archivo de salida: el backend corre en un solo proceso.
_LOCKS: dict[str, threading.Lock] = {}


def _cache_key(file_path: str) -> str:
    """Clave estable por ruta; coincide con la de ChainedSubtitleService paso 0."""
    return hashlib.md5(file_path.encode()).hexdigest()[:12]


def synced_subtitle_path(cache_dir: str, file_path: str, language: str) -> str:
    """Dónde queda el .vtt sincronizado de un archivo de vídeo."""
    name = f"sub_{_cache_key(file_path)}_{language}.synced.vtt"
    return os.path.join(cache_dir, name)


class AutoSyncSubtitlesUseCase:
    """Descarga y sincroniza subtítulos de un medio de forma automática."""

    def __init__(
        self,
        uow: MediaUnitOfWork,
        storage: IMediaStorage,
        subtitle_service: ISubtitleDownloader,
        sync_service: ISubtitleSynchronizer,
        cache_dir: str,
        files: IFileSystem,
    ):
        self._files = files
        self._uow = uow
        self._storage = storage
        self._subtitle_service = subtitle_service
        self._sync_service = sync_service
        self._cache_dir = cache_dir

    def execute(
        self,
        media_type: str,
        media_id: str,
        language: str = "es",
        force: bool = False,
    ) -> str | None:
        """
        Devuelve los subtítulos sincronizados del medio, creándolos si faltan.

        Con force=True se vuelven a descargar y sincronizar.

        Returns:
            Ruta del .vtt sincronizado, o None si no hay subtítulos.

        Raises:
            NotFoundException: si no existe el contenido o su archivo.
        """
        media_type = (media_type or "").strip()
        media_id = (media_id or "").strip()
        if not media_type or not media_id:
            raise ValidationException("media_type y media_id son requeridos")

        entity, media_file = self._resolve_media(media_type, media_id)

        cache_key = _cache_key(media_file.path)
        synced_path = synced_subtitle_path(self._cache_dir, media_file.path, language)
        with _LOCKS.setdefault(synced_path, threading.Lock()):
            if not force and self._files.exists(synced_path):
                return synced_path
            return self._download_and_sync(
                entity, media_file, language, cache_key, synced_path
            )

    def _download_and_sync(
        self, entity, media_file, language: str, cache_key: str, synced_path: str
    ) -> str | None:
        # Metadatos del catálogo para búsqueda precisa en OpenSubtitles
        imdb_id = getattr(entity, "imdb_id", None)

        # 1. Descargar el subtítulo RAW (SRT) desde OpenSubtitles
        raw_srt_path = os.path.join(
            self._cache_dir, f"sub_{cache_key}_{language}.raw.srt"
        )
        downloaded = self._subtitle_service.download_raw_subtitle(
            media_file.path,
            language,
            raw_srt_path,
            imdb_id=imdb_id,
        )
        if not downloaded:
            # No hay subtítulos disponibles (sin API key, sin IMDB ID, sin resultados)
            return None

        # 2. Sincronizar con alass-cli (fallback ffsubsync) y guardar como VTT
        result = self._sync_service.sync_subtitle(
            raw_srt_path,
            synced_path,
            video_path=media_file.path,
        )

        self._remove_raw_subtitle(raw_srt_path)
        return result

    def _remove_raw_subtitle(self, raw_srt_path: str) -> None:
        try:
            if self._files.exists(raw_srt_path):
                self._files.remove(raw_srt_path)
        except OSError as error:
            logger.warning("No se pudo borrar %s: %s", raw_srt_path, error)

    def _resolve_media(self, media_type: str, media_id: str):
        """Entidad del catálogo y su archivo; falla si falta alguno."""
        entity = self._get_entity(media_type, media_id)
        if entity is None:
            raise NotFoundException("Contenido", media_id)
        media_file = self._storage.resolve(entity.path)
        if media_file is None:
            raise NotFoundException("Archivo multimedia", media_id)
        return entity, media_file

    def _get_entity(self, media_type: str, media_id: str):
        """Obtiene la entidad (Movie o Episode) del catálogo."""
        if media_type == MediaType.MOVIE.value:
            return self._uow.movies.get_by_id(media_id)
        if media_type == MediaType.EPISODE.value:
            return self._uow.series.get_episode_by_id(media_id)
        return None

"""Caso de uso US-0XX: Descarga y sincroniza subtítulos automáticamente (auto-sync).

Estrategia (idéntica a legacy):
  1. Obtener la entidad del catálogo y su ruta de archivo.
  2. Descargar el subtítulo RAW (SRT) desde OpenSubtitles.
  3. Alinear estructuralmente con alass-cli (fallback ffsubsync).
  4. Convertir a WebVTT y guardar en caché.
  5. Devolver la ruta del VTT sincronizado listo para servir.

Devuelve None si no hay subtítulos disponibles o si la sincronización falla.
"""

import os

from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import IMediaStorage
from src.player.domain.ports.out.services.subtitle_service import (
    ISubtitleDownloader,
    ISubtitleSynchronizer,
)
from src.player.domain.ports.out.unit_of_work import MediaUnitOfWork
from src.shared.exceptions import ValidationException
from src.shared.kernel.files import IFileSystem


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
        language: str | None = "es",
    ) -> str:
        """
        Descarga y sincroniza los subtítulos del medio indicado.

        Returns:
            Ruta absoluta al fichero .vtt sincronizado.

        Raises:
            RuntimeError: si no se puede descargar o sincronizar los subtítulos.
        """
        media_type = (media_type or "").strip()
        media_id = (media_id or "").strip()
        if not media_type or not media_id:
            raise ValidationException("media_type y media_id son requeridos")

        # Obtener entidad del catálogo y su ruta de archivo
        entity = self._get_entity(media_type, media_id)
        if entity is None:
            raise RuntimeError(f"Contenido no encontrado en catálogo: {media_id}")

        media_file = self._storage.resolve(entity.path)
        if media_file is None:
            raise RuntimeError(
                f"Archivo no encontrado en almacenamiento: {entity.path}"
            )

        # Metadatos del catálogo para búsqueda precisa en OpenSubtitles
        imdb_id = getattr(entity, "imdb_id", None)

        # 1. Descargar el subtítulo RAW (SRT) desde OpenSubtitles
        cache_key = self._cache_key(media_file.path, language)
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
        synced_path = os.path.join(self._cache_dir, f"sub_{cache_key}_{language}.vtt")
        result = self._sync_service.sync_subtitle(
            raw_srt_path,
            synced_path,
            video_path=media_file.path,
        )

        # 3. Limpiar el SRT raw temporal
        try:
            if self._files.exists(raw_srt_path):
                self._files.remove(raw_srt_path)
        except OSError:
            pass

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

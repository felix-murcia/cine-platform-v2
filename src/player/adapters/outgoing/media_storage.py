"""Adaptador de salida - Almacenamiento multimedia en filesystem local."""

import mimetypes
import os

from src.player.domain.ports.out.services import IMediaStorage, MediaFile
from src.shared.adapters.path_containment import is_within
from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER


class FilesystemMediaStorage(IMediaStorage):
    """Almacenamiento multimedia en filesystem local.

    Usa MOVIES_FOLDER y SERIES_FOLDER como bases para resolver rutas.
    Las entidades del dominio guardan rutas relativas (ej. "movies/archivo.mkv"
    o "series/Serie/S01E01.mkv") que se resuelven contra estas bases.
    """

    def __init__(
        self,
        movies_base: str = MOVIES_FOLDER,
        series_base: str = SERIES_FOLDER,
    ):
        self._movies_base = os.path.abspath(movies_base)
        self._series_base = os.path.abspath(series_base)

    def resolve(self, relative_path: str) -> MediaFile | None:
        """Resuelve una ruta relativa a un archivo físico completo.

        La ruta relativa puede empezar con "movies/" o "series/" para
        indicar en qué base buscar. Si no tiene prefijo, se intenta
        en ambas bases. Admite rutas absolutas (ej. "/media/movies/..."):
        en ese caso se usan directamente sin anteponer la base.
        """
        if not relative_path:
            return None
        media_file = self._locate(relative_path)
        bases = [self._movies_base, self._series_base]
        if media_file is None or not is_within(os.path.abspath(media_file.path), bases):
            return None
        return media_file

    def _locate(self, relative_path: str) -> MediaFile | None:
        # Ruta absoluta: usar directamente (algunas entidades guardan
        # paths absolutos en lugar de relativos).
        if os.path.isabs(relative_path):
            return (
                self._to_media_file(relative_path)
                if self.file_exists(relative_path)
                else None
            )

        # Normalizar separadores
        relative_path = relative_path.lstrip("/")

        # Intentar con prefijo explícito
        if relative_path.startswith("movies/"):
            full_path = os.path.join(self._movies_base, relative_path[len("movies/") :])
            return (
                self._to_media_file(full_path) if self.file_exists(full_path) else None
            )

        if relative_path.startswith("series/"):
            full_path = os.path.join(self._series_base, relative_path[len("series/") :])
            return (
                self._to_media_file(full_path) if self.file_exists(full_path) else None
            )

        # Sin prefijo: buscar en ambas bases
        for base in (self._movies_base, self._series_base):
            full_path = os.path.join(base, relative_path)
            if self.file_exists(full_path):
                return self._to_media_file(full_path)

        return None

    def file_exists(self, path: str) -> bool:
        """Verifica si un archivo existe en la ruta absoluta dada."""
        return os.path.isfile(path)

    def get_file_size(self, path: str) -> int:
        """Obtiene el tamaño del archivo en bytes."""
        try:
            return os.path.getsize(path)
        except OSError:
            return 0

    def guess_mime_type(self, path: str) -> str:
        """Adivina el tipo MIME basado en la extensión."""
        mime_type, _ = mimetypes.guess_type(path)
        return mime_type or "application/octet-stream"

    def _to_media_file(self, path: str) -> MediaFile:
        return MediaFile(
            path=path,
            size=self.get_file_size(path),
            mime_type=self.guess_mime_type(path),
        )

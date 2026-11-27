"""Filesystem discovery and classification for catalog sync.

Pure application helper: no repositories, metadata, posters, transactions,
framework, or global configuration.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable

from src.shared.kernel.files import IFileSystem

logger = logging.getLogger(__name__)


class CatalogFileScanner:
    """Discovers and classifies media files under configured folders."""

    def __init__(self, files: IFileSystem, movies_folder: str | None = None) -> None:
        self._files = files
        self._movies_folder = movies_folder

    def find_all_video_files(
        self,
        base_path: str | None,
        is_video_file: Callable[[str], bool] | None = None,
    ) -> list[str]:
        """Encuentra todos los archivos de video en una carpeta (recorre subcarpetas).

        Sólo incluye archivos que estén dentro de subcarpetas (no en el nivel
        raíz), para evitar que la propia carpeta raíz (ej. "/series") sea
        tomada como nombre de serie.
        """
        files: list[str] = []
        if not base_path:
            logger.warning("Carpeta de sincronización no configurada: %s", base_path)
            return files
        base_path_obj = os.path.expanduser(base_path)
        if not self._files.exists(base_path_obj):
            logger.warning("Carpeta %s no existe: %s", base_path, base_path_obj)
            return files

        video_filter = is_video_file or self.is_video_file
        for root, _, filenames in self._files.walk(base_path_obj):
            # Saltar el nivel raíz: sus archivos no se procesan, pero os.walk
            # sigue recursando en subdirectorios.
            if os.path.normpath(root) == os.path.normpath(base_path_obj):
                continue

            # Archivos en subdirectorios (serie/S01/archivo.mp4): sí incluyen
            for filename in filenames:
                if video_filter(filename):
                    files.append(os.path.join(root, filename))
        return files

    @staticmethod
    def is_video_file(filename: str) -> bool:
        video_extensions = {".mp4", ".mkv", ".avi", ".m4v", ".wmv", ".flv", ".webm"}
        return os.path.splitext(filename.lower())[1] in video_extensions

    def extract_category_from_path(self, file_path: str) -> str | None:
        """Extrae la categoría (carpeta padre inmediata) de la ruta del archivo.

        El legacy organiza las películas por carpeta (action, comedia, terror...).
        Esta carpeta se reutiliza como género cuando encontrado IMDB no provee metadatos.
        """
        if not self._movies_folder:
            return None
        try:
            rel = os.path.relpath(file_path, self._movies_folder)
            parts = rel.split(os.sep)
            if len(parts) > 1:
                return parts[0]
        except ValueError:
            return None
        return None

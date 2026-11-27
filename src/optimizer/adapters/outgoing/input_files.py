"""Búsqueda del vídeo de entrada en las carpetas de descarga."""

import logging
import os
from collections.abc import Sequence

from src.optimizer.domain.ports.out.input_files import IInputFiles

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = (".mkv", ".mp4", ".avi", ".mov", ".webm", ".m4v")


class FilesystemInputFiles(IInputFiles):
    def __init__(self, search_paths: Sequence[str]):
        self._search_paths = search_paths

    def is_file(self, path: str | None) -> bool:
        if not path:
            return False
        try:
            return os.path.isfile(path)
        except OSError:
            return False

    def find_by_name(self, filename: str) -> str | None:
        return self._exact(filename) or self._in_subfolders(filename)

    def _exact(self, filename: str) -> str | None:
        """Nombre tal cual en cada carpeta y, después, añadiendo extensión."""
        extensions = [
            ext for ext in VIDEO_EXTENSIONS if not filename.lower().endswith(ext)
        ]
        names = [(base, filename) for base in self._search_paths]
        names += [
            (base, filename + ext) for base in self._search_paths for ext in extensions
        ]
        candidates = (os.path.join(base, name) for base, name in names)
        return next(filter(os.path.isfile, candidates), None)

    def _in_subfolders(self, filename: str) -> str | None:
        wanted = filename.lower()
        for base in filter(os.path.exists, self._search_paths):
            try:
                found = self._scan(base, wanted)
            except OSError as error:
                logger.warning("Error listando %s: %s", base, error)
                continue
            if found:
                return found
        return None

    @staticmethod
    def _scan(base: str, wanted: str) -> str | None:
        for item in os.listdir(base):
            folder = os.path.join(base, item)
            if not os.path.isdir(folder):
                continue
            for name in os.listdir(folder):
                lower = name.lower()
                if wanted in lower and lower.endswith(VIDEO_EXTENSIONS):
                    return os.path.join(folder, name)
        return None

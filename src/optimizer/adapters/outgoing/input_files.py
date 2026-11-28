"""Búsqueda del vídeo de entrada en las carpetas de descarga."""

import logging
import os
from collections.abc import Sequence

from src.optimizer.domain.ports.out.input_files import IInputFiles
from src.shared.adapters.path_containment import is_within

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = (".mkv", ".mp4", ".avi", ".mov", ".webm", ".m4v")


class FilesystemInputFiles(IInputFiles):
    def __init__(self, search_paths: Sequence[str], allowed_bases: list[str]):
        self._search_paths = search_paths
        self._allowed_bases = allowed_bases

    def is_file(self, path: str | None) -> bool:
        if not path or not is_within(path, self._allowed_bases):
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
        """Nombre exacto; si no, la única coincidencia parcial."""
        wanted = filename.lower()
        videos = [
            path
            for base in filter(os.path.exists, self._search_paths)
            for path in self._videos(base)
            if wanted in os.path.basename(path).lower()
        ]
        exact = (path for path in videos if self._is_named(path, wanted))
        found = next(exact, None)
        if found or len(videos) < 2:
            return found or next(iter(videos), None)
        logger.warning("Varios vídeos coinciden con %s: no se elige ninguno", filename)
        return None

    @staticmethod
    def _is_named(path: str, wanted: str) -> bool:
        name = os.path.basename(path).lower()
        return wanted in (name, os.path.splitext(name)[0])

    @staticmethod
    def _videos(base: str) -> list[str]:
        """Vídeos de las subcarpetas inmediatas."""
        try:
            return [
                os.path.join(base, item, name)
                for item in sorted(os.listdir(base))
                if os.path.isdir(os.path.join(base, item))
                for name in sorted(os.listdir(os.path.join(base, item)))
                if name.lower().endswith(VIDEO_EXTENSIONS)
            ]
        except OSError as error:
            logger.warning("Error listando %s: %s", base, error)
            return []

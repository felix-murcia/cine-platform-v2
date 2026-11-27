"""Adaptador de salida file finder - localiza archivos multimedia en disco"""

import os

from src.player.domain.ports.out.services import IFileFinder


class FileFinder(IFileFinder):
    """Localiza archivos multimedia en el almacenamiento local."""

    def __init__(self, base_path: str = ""):
        self._base_path = base_path

    def file_exists(self, path: str) -> bool:
        return os.path.isfile(path)

    def get_file_size(self, path: str) -> int:
        try:
            return os.path.getsize(path)
        except OSError:
            return 0

    def find_file(self, path: str) -> str | None:
        if self.file_exists(path):
            return path
        return None

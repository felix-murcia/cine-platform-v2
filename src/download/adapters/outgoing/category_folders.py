"""Categorías de descarga como carpetas de la biblioteca."""

import os

from src.download.domain.ports.out import ICategoryFolders


class FilesystemCategoryFolders(ICategoryFolders):
    def __init__(self, base: str):
        self._base = base

    def list_categories(self) -> list[str]:
        if not os.path.isdir(self._base):
            return []
        return [
            entry
            for entry in os.listdir(self._base)
            if os.path.isdir(os.path.join(self._base, entry))
        ]

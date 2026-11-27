"""Removedor de los archivos originales de una descarga.

Reglas de seguridad:

- Solo borra dentro de la raíz de descargas (``DOWNLOADS_FOLDER``).
- Nunca borra dentro de las raíces protegidas (biblioteca de películas y
  series), ni siquiera cuando se llega a ellas por un symlink.
- Resuelve cada ruta antes de comparar, así ``..`` y los symlinks no permiten
  escapar de la raíz.
"""

import logging
from collections.abc import Iterable
from pathlib import Path

logger = logging.getLogger(__name__)


class DownloadedFilesRemover:
    """Implementación de ``IDownloadedFilesRemover`` sobre el sistema de archivos."""

    def __init__(self, download_root: str, protected_roots: Iterable[str]):
        self._root = Path(download_root).resolve()
        self._protected = [Path(root).resolve() for root in protected_roots]

    def remove(self, download_dir: str, files: list[dict]) -> list[str]:
        if not download_dir:
            return []

        base = Path(download_dir).resolve()
        if not self._is_inside(base, self._root):
            logger.warning(
                "[DownloadedFilesRemover] download_dir fuera de la raíz: %s", base
            )
            return []

        removed: list[str] = []
        for entry in files or []:
            target = self._resolve_target(base, entry)
            if target is None:
                continue
            try:
                target.unlink()
            except OSError as exc:
                logger.warning(
                    "[DownloadedFilesRemover] No se pudo borrar %s: %s", target, exc
                )
                continue
            removed.append(str(target))
            self._prune_empty_dirs(target.parent, base)

        return removed

    def _resolve_target(self, base: Path, entry: dict) -> Path | None:
        name = entry.get("name") if isinstance(entry, dict) else None
        if not name:
            return None

        target = (base / name).resolve()
        if not self._is_inside(target, self._root):
            logger.warning(
                "[DownloadedFilesRemover] Ruta fuera de la raíz de descargas: %s",
                target,
            )
            return None
        if any(self._is_inside(target, root) for root in self._protected):
            logger.warning(
                "[DownloadedFilesRemover] Ruta protegida, no se borra: %s", target
            )
            return None
        if not target.is_file():
            return None
        return target

    def _prune_empty_dirs(self, directory: Path, base: Path) -> None:
        current = directory
        while current != base and self._is_inside(current, base):
            try:
                current.rmdir()
            except OSError:
                return
            current = current.parent

    @staticmethod
    def _is_inside(path: Path, root: Path) -> bool:
        return path == root or root in path.parents

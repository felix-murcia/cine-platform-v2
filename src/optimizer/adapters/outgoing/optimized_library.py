"""Biblioteca en disco y volúmenes compartidos con ffmpeg-api-prod."""

import logging
import os
import shutil

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out.library import IOptimizedLibrary
from src.optimizer.domain.services.optimized_filename_sanitizer import (
    sanitize_optimized_filename,
)
from src.shared.adapters.path_containment import is_single_segment

logger = logging.getLogger(__name__)


class FilesystemOptimizedLibrary(IOptimizedLibrary):
    def __init__(
        self,
        movies_folder: str,
        downloads: str = "/downloads/",
        shared_input: str = "/shared/input/",
        shared_outputs: str = "/shared/outputs",
    ):
        self._movies_folder = movies_folder
        self._downloads = downloads
        self._shared_input = shared_input
        self._shared_outputs = shared_outputs.rstrip("/")

    def destination(self, job: OptimizationJob) -> str:
        """`<biblioteca>/<categoría>/Titulo-(YYYY)-optimized.mp4`."""
        raw_name = (
            job.output_path
            or job.filename
            or (os.path.basename(job.input_path) if job.input_path else "")
        )
        filename = sanitize_optimized_filename(raw_name)
        category = job.category or ""
        if category and not is_single_segment(category):
            raise ValueError(f"Categoría no válida: {category}")
        return os.path.join(self._movies_folder, category, filename)

    def exists(self, path: str) -> bool:
        return os.path.exists(path)

    def engine_input(self, path: str) -> str:
        return self._remap(path, self._shared_input)

    def engine_output(self, path: str) -> str:
        """El motor solo escribe en el volumen compartido y no crea carpetas."""
        if path.startswith(self._downloads):
            return self._remap(path, self._shared_outputs + "/")
        if path.startswith(self._movies_folder.rstrip("/") + "/"):
            return self._staged(path)
        return path

    def publish(self, path: str) -> bool:
        if not path:
            return False
        staged = self._staged(path)
        if os.path.exists(path):
            # Sin archivo en staging ya se movió; con él, hay un conflicto.
            if not os.path.isfile(staged):
                return True
            logger.error("El destino ya existe, no se sobrescribe: %s", path)
            return False
        if not os.path.isfile(staged):
            logger.warning("No hay archivo en %s para mover a %s", staged, path)
            return False
        if not self._copy(staged, path):
            return False
        self._discard(staged)
        logger.info("Archivo movido a destino final: %s -> %s", staged, path)
        return True

    def _remap(self, path: str, target: str) -> str:
        if path.startswith(self._downloads):
            return path.replace(self._downloads, target, 1)
        return path

    def _staged(self, path: str) -> str:
        return os.path.join(self._shared_outputs, os.path.basename(path))

    @staticmethod
    def _copy(source: str, path: str) -> bool:
        """Copia a un temporal junto al destino: nunca se ve un parcial."""
        partial = f"{path}.part"
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            shutil.copyfile(source, partial)
            os.replace(partial, path)
        except Exception:
            if os.path.exists(partial):
                os.remove(partial)
            logger.exception("Error moviendo %s a %s", source, path)
            return False
        return True

    @staticmethod
    def _discard(staged: str) -> None:
        try:
            os.remove(staged)
        except OSError:
            logger.warning("Queda el staging sin borrar: %s", staged, exc_info=True)

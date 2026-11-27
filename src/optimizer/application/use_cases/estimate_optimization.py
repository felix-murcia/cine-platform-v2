"""Caso de uso: estimar tamaño de optimización de un archivo."""

import logging

from src.optimizer.domain.ports.out import IEncoderService
from src.optimizer.domain.ports.out.library import IOptimizedLibrary

logger = logging.getLogger(__name__)


class EstimateOptimizationUseCase:
    """Estima el tamaño resultante (en bytes) de optimizar un archivo con un perfil."""

    def __init__(self, encoder_service: IEncoderService, library: IOptimizedLibrary):
        self._encoder = encoder_service
        self._library = library

    def execute(self, file_path: str, profile: str = "balanced") -> int:
        """Devuelve el tamaño estimado en bytes. Retorna 0 si el encoder falla."""
        try:
            source = self._library.engine_input(file_path)
            return int(self._encoder.estimate_size(source, profile) or 0)
        except Exception:
            logger.warning("No se pudo estimar %s", file_path, exc_info=True)
            return 0

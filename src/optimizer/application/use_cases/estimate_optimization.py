"""Caso de uso: estimar tamaño de optimización de un archivo."""

from src.optimizer.domain.ports.out import IEncoderService


class EstimateOptimizationUseCase:
    """Estima el tamaño resultante (en bytes) de optimizar un archivo con un perfil."""

    def __init__(self, encoder_service: IEncoderService):
        self._encoder = encoder_service

    def execute(self, file_path: str, profile: str = "balanced") -> int:
        """Devuelve el tamaño estimado en bytes. Retorna 0 si el encoder falla."""
        try:
            return int(self._encoder.estimate_size(file_path, profile) or 0)
        except Exception:  # noqa: BLE001 - infra falla, se reporta como cero
            return 0

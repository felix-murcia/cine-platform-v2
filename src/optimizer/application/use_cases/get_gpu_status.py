"""Caso de uso: consultar disponibilidad de GPU del servicio de codificación."""
from src.optimizer.domain.ports.out import IEncoderService


class GetGpuStatusUseCase:
    """Indica si FFmpeg reporta una GPU usable para la optimización."""

    def __init__(self, encoder: IEncoderService):
        self._encoder = encoder

    def execute(self):
        return {"gpu_available": bool(self._encoder.gpu_available())}

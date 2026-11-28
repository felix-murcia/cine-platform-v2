"""Caso de uso: procesar un trabajo de optimización con el encoder FFmpeg (asíncrono, como legacy).

Flujo:
  1. Obtiene el trabajo por id (objeto de dominio).
  2. Llama a TorrentOptimizerService.start_optimization() que:
     - Si no hay input_path/output_path, intenta obtenerlos de Transmission (fallback legacy).
     - Lanza hilos de monitoreo + llamada a ffmpeg-api-prod.
  3. Retorna inmediatamente el job_id.
"""

from src.optimizer.domain.models import STARTABLE_JOB_STATUSES
from src.optimizer.domain.ports.out import IOptimizationQueue, IOptimizationStarter
from src.shared.exceptions import NotFoundException, ValidationException


class ProcessOptimizationJobUseCase:
    """Ejecuta la optimización de un trabajo usando el servicio FFmpeg de forma asíncrona."""

    def __init__(
        self,
        queue: IOptimizationQueue,
        optimizer_service: IOptimizationStarter,
    ):
        self._queue = queue
        self._optimizer_service = optimizer_service

    def execute(self, job_id: str) -> dict:
        """Inicia el procesamiento asíncrono del trabajo. Devuelve un dict con el resultado."""
        job = self._queue.get_status(job_id)
        if job is None:
            raise NotFoundException("OptimizationJob", job_id)
        if job.status not in STARTABLE_JOB_STATUSES:
            # Relanzar uno activo duplicaría ffmpeg sobre la misma salida.
            raise ValidationException(
                f"No se puede procesar un trabajo en estado '{job.status}'"
            )

        # Iniciar procesamiento asíncrono (no bloqueante).
        # TorrentOptimizerService.start_optimization() se encarga de resolver
        # input_path/output_path vía Transmission si no vienen definidos.
        self._optimizer_service.start_optimization(job_id)

        return {
            "id": str(job.id),
            "status": job.status,
            "progress": job.progress,
            "message": "Optimización iniciada. Consulte el progreso en GET /optimizer/optimize-torrent/status/{id}.",
        }

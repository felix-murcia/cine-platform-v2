"""Caso de uso: procesar un trabajo de optimización con el encoder FFmpeg (asíncrono, como legacy).

Flujo:
  1. Obtiene el trabajo por id (objeto de dominio).
  2. Llama a TorrentOptimizerService.start_optimization() que:
     - Si no hay input_path/output_path, intenta obtenerlos de Transmission (fallback legacy).
     - Lanza hilos de monitoreo + llamada a ffmpeg-api-prod.
  3. Retorna inmediatamente el job_id.
"""

from src.optimizer.application.use_cases.get_optimization_job_status import (
    GetOptimizationJobStatusUseCase,
)
from src.optimizer.domain.ports.out import IOptimizationQueue


class ProcessOptimizationJobUseCase:
    """Ejecuta la optimización de un trabajo usando el servicio FFmpeg de forma asíncrona."""

    def __init__(self, queue: IOptimizationQueue, optimizer_service):
        self._queue = queue
        self._optimizer_service = optimizer_service

    def execute(self, job_id: str) -> dict:
        """Inicia el procesamiento asíncrono del trabajo. Devuelve un dict con el resultado."""
        job = self._queue.get_status(job_id)
        if job is None:
            raise ValueError(f"Trabajo de optimización no encontrado: {job_id}")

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

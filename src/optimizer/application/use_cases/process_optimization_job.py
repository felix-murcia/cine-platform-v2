"""Caso de uso: procesar un trabajo de optimización con el encoder FFmpeg (asíncrono, como legacy).

Flujo:
  1. Obtiene el trabajo por id (objeto de dominio).
  2. Valida que tenga input_path y output_path.
  3. Llama a TorrentOptimizerService.start_optimization() que lanza el procesamiento
     asíncrono (hilos de monitoreo + llamada a ffmpeg-api-prod).
  4. Retorna inmediatamente el process_id (job_id).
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

        if not job.input_path or not job.output_path:
            raise ValueError(
                "El trabajo no tiene input_path ni output_path definidos"
            )

        # Iniciar procesamiento asíncrono (no bloqueante)
        self._optimizer_service.start_optimization(job_id)

        return {
            "id": str(job.id),
            "status": job.status,
            "progress": job.progress,
            "message": "Optimización iniciada. Consulte el progreso en GET /optimizer/optimize-torrent/status/{id}.",
        }

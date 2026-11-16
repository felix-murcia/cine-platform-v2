"""Caso de uso: procesar un trabajo de optimización con el encoder FFmpeg."""
from src.optimizer.application.use_cases.get_optimization_job_status import (
    GetOptimizationJobStatusUseCase,
)
from src.optimizer.domain.ports.out import IEncoderService, IOptimizationQueue


class ProcessOptimizationJobUseCase:
    """Ejecuta la optimización de un trabajo usando el servicio FFmpeg.

    Flujo:
      1. Obtiene el trabajo por id.
      2. Lo pasa a estado "started".
      3. Llama a IEncoderService.encode(input_path, output_path, profile).
      4. Si ok: marca "completed" con progress 100 y result_file_path.
      5. Si error: marca "failed" con error_message.
    """

    def __init__(self, queue: IOptimizationQueue, encoder: IEncoderService):
        self._queue = queue
        self._encoder = encoder

    def execute(self, job_id: str) -> dict:
        """Procesa el trabajo de optimización. Devuelve un dict con el resultado."""
        status_uc = GetOptimizationJobStatusUseCase(self._queue)
        job = status_uc.execute(job_id)
        if job is None:
            raise ValueError(f"Trabajo de optimización no encontrado: {job_id}")

        if not job.input_path or not job.output_path:
            raise ValueError(
                "El trabajo no tiene input_path ni output_path definidos"
            )

        job.start()
        self._queue.update_job(job)

        try:
            result = self._encoder.encode(
                job.input_path, job.output_path, job.profile
            )

            if result.get("ok") is False:
                job.set_error(result.get("error", "optimización falló"))
                self._queue.update_job(job)
                return {
                    "id": str(job.id),
                    "status": job.status,
                    "progress": job.progress,
                    "error": job.error_message,
                }

            job.update_progress(100.0)
            job.complete(result.get("output_path", job.output_path))
            self._queue.update_job(job)
            return {
                "id": str(job.id),
                "status": job.status,
                "progress": job.progress,
                "result_file_path": job.result_file_path,
            }
        except Exception as exc:  # noqa: BLE001 - infra falla se reporta como error
            job.set_error(str(exc))
            self._queue.update_job(job)
            return {
                "id": str(job.id),
                "status": job.status,
                "progress": job.progress,
                "error": job.error_message,
            }

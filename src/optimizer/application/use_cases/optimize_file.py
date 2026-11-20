"""Caso de uso: optimizar un archivo arbitrario (sin pasar por Transmission)."""

from uuid import uuid4

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IEncoderService, IOptimizationQueue


class OptimizeFileUseCase:
    """Ejecuta la optimización de un archivo de video con un perfil dado."""

    def __init__(self, queue: IOptimizationQueue, encoder: IEncoderService):
        self._queue = queue
        self._encoder = encoder

    def execute(self, file_path: str, profile: str = "balanced") -> dict:
        profile = profile or "balanced"
        job = OptimizationJob(movie_id=str(uuid4()), status="queued", profile=profile)
        job = self._queue.enqueue(job)

        job.start()
        self._queue.update_job(job)

        output_path = f"{file_path}.optimized"
        result = self._encoder.encode(file_path, output_path, profile)

        if result.get("ok") is False:
            job.set_error(result.get("error", "optimización falló"))
            self._queue.update_job(job)
            return {
                "id": str(job.id),
                "status": job.status,
                "profile": job.profile,
                "error": job.error_message,
            }

        job.complete(result.get("output_path", output_path))
        self._queue.update_job(job)
        return {
            "id": str(job.id),
            "status": job.status,
            "profile": job.profile,
            "result_file_path": job.result_file_path,
        }

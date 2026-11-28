"""Caso de uso: optimizar un archivo arbitrario (sin pasar por Transmission)."""

import os
from collections.abc import Callable
from uuid import uuid4

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue
from src.shared.exceptions import ValidationException


class OptimizeFileUseCase:
    """Encola un archivo y lanza su codificación en segundo plano."""

    def __init__(
        self,
        queue: IOptimizationQueue,
        optimizer_service,
        is_file: Callable[[str], bool],
    ):
        self._queue = queue
        self._optimizer_service = optimizer_service
        self._is_file = is_file

    def execute(self, file_path: str, profile: str = "balanced") -> dict:
        if not self._is_file(file_path):
            raise ValidationException(f"El archivo no existe: {file_path}")

        job = self._queue.enqueue(
            OptimizationJob(
                movie_id=str(uuid4()),
                status="queued",
                profile=profile or "balanced",
                input_path=file_path,
                filename=os.path.basename(file_path),
            )
        )
        job_id = str(job.id)
        self._optimizer_service.start_optimization(job_id)
        started = self._queue.get_status(job_id)
        assert started is not None, "el trabajo recién encolado debe existir"
        return {"id": job_id, "status": started.status, "profile": started.profile}

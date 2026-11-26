"""Caso de uso: actualizar estado de trabajo de optimización"""

from src.optimizer.domain.models import JOB_STATUSES, OptimizationJob
from src.optimizer.domain.ports.out.repositories import (
    IOptimizationJobRepository,
    IOptimizationJobWriter,
)
from src.shared.exceptions import NotFoundException, ValidationException


class UpdateOptimizationJobStatusUseCase:
    """Actualiza el estado de un trabajo de optimización existente."""

    def __init__(
        self,
        job_reader: IOptimizationJobRepository,
        job_writer: IOptimizationJobWriter,
    ):
        self._job_reader = job_reader
        self._job_writer = job_writer

    def execute(self, job_id: str, status: str) -> OptimizationJob:
        """
        Actualiza el estado de un trabajo de optimización.

        Args:
            job_id: Identificador del trabajo.
            status: Nuevo estado.

        Returns:
            Trabajo actualizado.

        Raises:
            ValueError: si job_id está vacío.
            NotFoundException: si el trabajo no existe.
        """
        job_id = (job_id or "").strip()
        if not job_id:
            raise ValidationException("job_id no puede estar vacío")

        if status not in JOB_STATUSES:
            raise ValidationException(f"estado no valido: {status}")

        job = self._job_reader.get_by_id(job_id)
        if job is None:
            raise NotFoundException("OptimizationJob", job_id)

        job.update_status(status)
        return self._job_writer.update(job)

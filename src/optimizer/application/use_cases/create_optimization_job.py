"""Caso de uso: crear trabajo de optimización"""

from src.optimizer.domain.models import JOB_STATUSES, OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationJobWriter
from src.shared.exceptions import ValidationException
from src.shared.kernel.ids import parse_id


class CreateOptimizationJobUseCase:
    """Crea un trabajo de optimización de video."""

    def __init__(self, job_writer: IOptimizationJobWriter):
        self._job_writer = job_writer

    def execute(self, movie_id, status: str, profile: str) -> OptimizationJob:
        """
        Crea y persiste un trabajo de optimización.

        Args:
            movie_id: Identificador de la película a optimizar.
            status: Estado inicial del trabajo.
            profile: Perfil de optimización a aplicar.

        Returns:
            Trabajo creado y persistido.

        Raises:
            ValueError: si movie_id está vacío.
        """
        movie_id = (movie_id or "").strip()
        if not movie_id:
            raise ValidationException("movie_id no puede estar vacío")

        if status and status not in JOB_STATUSES:
            raise ValidationException(f"estado no valido: {status}")

        job = OptimizationJob(
            movie_id=parse_id(movie_id, "movie_id"),
            status=status or "queued",
            profile=profile or "",
        )
        return self._job_writer.save(job)

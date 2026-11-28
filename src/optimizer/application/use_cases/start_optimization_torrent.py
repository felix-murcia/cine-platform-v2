"""Caso de uso: iniciar optimización de un torrent (o película)."""

from uuid import uuid4

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue
from src.shared.exceptions import ValidationException
from src.shared.kernel.ids import parse_id


class StartOptimizationTorrentUseCase:
    """Encola un trabajo de optimización para un torrent o película."""

    def __init__(self, queue: IOptimizationQueue):
        self._queue = queue

    def execute(
        self,
        torrent_id=None,
        movie_id=None,
        profile="balanced",
        input_path=None,
        output_path=None,
        category=None,
        filename=None,
    ) -> OptimizationJob:
        """Crea el trabajo en estado queued y lo encola. Requiere al menos un id."""
        if not torrent_id and not movie_id:
            raise ValidationException("Se requiere torrent_id o movie_id")

        job = OptimizationJob(
            movie_id=parse_id(movie_id, "movie_id") if movie_id else uuid4(),
            status="queued",
            profile=profile or "balanced",
            input_path=input_path,
            output_path=output_path,
            category=category,
            torrent_id=str(torrent_id) if torrent_id else None,
            filename=filename,
        )
        return self._queue.enqueue(job)

"""Caso de uso: encolar una optimización e intentar arrancarla."""

import logging
from collections.abc import Callable

from src.optimizer.application.use_cases.process_optimization_job import (
    ProcessOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.start_optimization_torrent import (
    StartOptimizationTorrentUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue, IOptimizationStarter

logger = logging.getLogger(__name__)


class LaunchOptimizationUseCase:
    def __init__(
        self,
        queue: IOptimizationQueue,
        optimizer: Callable[[], IOptimizationStarter],
    ):
        self._queue = queue
        self._optimizer = optimizer

    def execute(self, **request) -> OptimizationJob:
        """Si no puede arrancar, el trabajo queda encolado para reintentarlo."""
        job = StartOptimizationTorrentUseCase(self._queue).execute(**request)
        logger.info(
            "Trabajo de optimización creado id=%s estado=%s input_path=%s output_path=%s",
            job.id,
            job.status,
            job.input_path,
            job.output_path,
        )
        try:
            ProcessOptimizationJobUseCase(self._queue, self._optimizer()).execute(
                str(job.id)
            )
            job = self._queue.get_status(str(job.id)) or job
            logger.info(
                "Procesamiento iniciado para el trabajo %s estado=%s api_process_id=%s",
                job.id,
                job.status,
                job.api_process_id,
            )
        except Exception:
            logger.exception(
                "No se pudo iniciar el procesamiento del trabajo %s", job.id
            )
        return job

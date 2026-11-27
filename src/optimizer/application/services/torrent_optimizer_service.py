"""Ciclo de vida de las optimizaciones: arrancar, cancelar y recuperar."""

import logging
from collections.abc import Callable

from src.optimizer.application.services.job_guard import (
    IN_PROGRESS_STATUSES,
    JobGuard,
)
from src.optimizer.application.services.monitor_optimization import (
    MonitorOptimization,
)
from src.optimizer.application.services.resolve_input_file import ResolveInputFile
from src.optimizer.application.services.start_optimization import StartOptimization
from src.optimizer.domain.ports.out import (
    IOptimizationCanceller,
    IOptimizationQueue,
    IOptimizationStarter,
    IOptimizerAPI,
)
from src.optimizer.domain.ports.out.engine import EngineMonitor, IBackgroundRunner
from src.optimizer.domain.ports.out.input_files import IInputFiles, TorrentFiles
from src.optimizer.domain.ports.out.library import IOptimizedLibrary

logger = logging.getLogger(__name__)


class TorrentOptimizerService(IOptimizationCanceller, IOptimizationStarter):
    def __init__(
        self,
        queue: IOptimizationQueue,
        api: IOptimizerAPI,
        files: IInputFiles,
        library: IOptimizedLibrary,
        encode_params: Callable[[str], list[str]],
        monitor_client: Callable[[], EngineMonitor],
        runner: IBackgroundRunner,
        transmission_client: TorrentFiles | None = None,
    ):
        self._queue = queue
        self._runner = runner
        self._guard = JobGuard(queue)
        self._monitor = MonitorOptimization(
            queue, api, library, monitor_client, self._guard
        )
        self._starter = StartOptimization(
            queue,
            api,
            library,
            ResolveInputFile(files, transmission_client),
            encode_params,
            runner,
            self._monitor,
            self._guard,
        )

    def start_optimization(self, job_id: str) -> str:
        with self._guard.start_lock:
            return self._starter.execute(job_id)

    def restart_optimization(self, job_id: str, allowed: frozenset[str]) -> bool:
        # Comprobar y reiniciar bajo el mismo lock: no se pisa otro arranque.
        with self._guard.start_lock:
            job = self._queue.get_status(job_id)
            if job is None or job.status not in allowed:
                return False
            job.reset_for_resume()
            self._queue.update_job(job)
            self._starter.execute(job_id, retry=True)
        return True

    def cancel_optimization(self, job_id: str) -> bool:
        # start_lock: un arranque en curso escribiría encima de la cancelación.
        with self._guard.start_lock, self._guard.lock:
            job = self._queue.get_status(job_id)
            if (
                job is None
                or job_id in self._guard.finalizing
                or job.status not in ("queued", *IN_PROGRESS_STATUSES)
            ):
                return False
            job.update_status("cancelled")
            self._queue.update_job(job)

        if job.api_process_id:
            self._monitor.cancel_in_engine(job.api_process_id)
        logger.info("Optimización cancelada: %s", job_id)
        return True

    def recover_interrupted(self) -> None:
        """Tras un reinicio, reanuda la monitorización o marca el fallo."""
        for job in self._queue.list_active():
            if job.status not in IN_PROGRESS_STATUSES:
                continue
            if job.api_process_id:
                self._runner.run(self._monitor.run, str(job.id))
            else:
                job.set_error("Interrumpido por un reinicio del servidor")
                self._queue.update_job(job)

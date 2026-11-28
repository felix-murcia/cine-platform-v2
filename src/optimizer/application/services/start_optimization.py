"""Arranca la codificación de un trabajo sin bloquear al llamante."""

import logging
import os
from collections.abc import Callable
from datetime import datetime

from src.optimizer.application.services.job_guard import (
    IN_PROGRESS_STATUSES,
    JobGuard,
)
from src.optimizer.application.services.monitor_optimization import (
    MonitorOptimization,
)
from src.optimizer.application.services.resolve_input_file import ResolveInputFile
from src.optimizer.domain.models import STARTABLE_JOB_STATUSES, OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue, IOptimizerAPI
from src.optimizer.domain.ports.out.engine import IBackgroundRunner
from src.optimizer.domain.ports.out.library import IOptimizedLibrary
from src.shared.exceptions import NotFoundException

logger = logging.getLogger(__name__)


class StartOptimization:
    def __init__(
        self,
        queue: IOptimizationQueue,
        engine: IOptimizerAPI,
        library: IOptimizedLibrary,
        resolve_input: ResolveInputFile,
        encode_params: Callable[[str], list[str]],
        runner: IBackgroundRunner,
        monitor: MonitorOptimization,
        guard: JobGuard,
    ):
        self._queue = queue
        self._engine = engine
        self._library = library
        self._resolve_input = resolve_input
        self._encode_params = encode_params
        self._runner = runner
        self._monitor = monitor
        self._guard = guard

    def execute(self, job_id: str, retry: bool = False) -> str:
        """Devuelve el job_id; la codificación sigue en segundo plano."""
        job = self._queue.get_status(job_id)
        if job is None:
            raise NotFoundException("OptimizationJob", job_id)
        if job.status not in STARTABLE_JOB_STATUSES:
            # Se comprueba aquí, bajo start_lock: pudo cancelarse entretanto.
            return job_id
        if job.status == "failed":
            retry = True
            # Sin esto el monitor nuevo seguiría el proceso del intento anterior
            job.reset_for_resume()
            self._queue.update_job(job)
        logger.info(
            "Iniciando job %s: torrent_id=%s, input=%s, output=%s, profile=%s",
            job_id,
            job.torrent_id,
            job.input_path,
            job.output_path,
            job.profile,
        )
        if not self._set_input(job):
            if retry:
                job.set_error("No se encuentra el archivo de entrada")
                self._queue.update_job(job)
        elif self._set_output(job_id, job):
            self._launch(job_id, job)
        return job_id

    def request_encoding(
        self,
        job_id: str,
        attempt: datetime | None,
        source: str,
        target: str,
        params: list[str],
    ) -> None:
        """Pide la codificación y guarda el process_id.

        `attempt` (started_at) identifica el intento: si entretanto se canceló,
        borró o relanzó el trabajo, el proceso recién creado se detiene.
        """
        try:
            process_id = self._engine.start_optimization(source, target, params)
        except Exception as exc:
            logger.exception("Error llamando al motor para %s", job_id)
            with self._guard.lock:
                job = self._current_attempt(job_id, attempt)
                if job:
                    job.set_error(f"Error al iniciar optimización: {exc}")
                    self._queue.update_job(job)
            return

        with self._guard.lock:
            job = self._current_attempt(job_id, attempt)
            if job:
                job.api_process_id = process_id
                self._queue.update_job(job)
        if job is None:
            self._monitor.cancel_in_engine(process_id)

    def _set_input(self, job: OptimizationJob) -> bool:
        """Sin entrada el trabajo queda en 'queued' para reintentarlo."""
        source = self._resolve_input.execute(job)
        if source != job.input_path:
            job.input_path = source
            self._queue.update_job(job)
        return bool(source)

    def _set_output(self, job_id: str, job: OptimizationJob) -> bool:
        """Fija el destino en la biblioteca; falla el trabajo si está ocupado."""
        try:
            job.output_path = self._library.destination(job)
        except ValueError as invalid:
            logger.warning("Job %s: %s", job_id, invalid)
            job.set_error(str(invalid))
            self._queue.update_job(job)
            return False
        error = None
        if self._library.exists(job.output_path):
            # No se sobrescribe la biblioteca ni se gasta GPU en balde.
            error = f"El destino ya existe en la biblioteca: {job.output_path}"
        elif self._output_in_use(job_id, job.output_path):
            error = (
                f"Otra optimización en curso genera el mismo archivo: {job.output_path}"
            )
        if error:
            job.set_error(error)
        self._queue.update_job(job)
        return error is None

    def _launch(self, job_id: str, job: OptimizationJob) -> None:
        job.start()
        self._queue.update_job(job)
        source = self._library.engine_input(str(job.input_path))
        target = self._library.engine_output(str(job.output_path))
        params = self._encode_params(job.profile)
        # El monitor arranca ya, sin esperar a que responda el motor
        self._runner.run(self._monitor.run, job_id)
        self._runner.run(
            self.request_encoding, job_id, job.started_at, source, target, params
        )
        logger.info("Optimización iniciada (async): %s", job_id)

    def _current_attempt(
        self, job_id: str, attempt: datetime | None
    ) -> OptimizationJob | None:
        job = self._guard.in_progress(job_id)
        return job if job and job.started_at == attempt else None

    def _output_in_use(self, job_id: str, output_path: str) -> bool:
        """El staging es plano: dos trabajos activos no pueden compartir nombre."""
        name = os.path.basename(output_path)
        return any(
            str(other.id) != job_id
            and other.status in IN_PROGRESS_STATUSES
            and os.path.basename(other.output_path or "") == name
            for other in self._queue.list_active()
        )

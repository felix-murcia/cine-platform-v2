"""Sigue una codificación hasta que termina y publica el resultado."""

import logging
import time
from collections.abc import Callable

from src.optimizer.application.services.job_guard import JobGuard
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue, IOptimizerAPI
from src.optimizer.domain.ports.out.engine import (
    ENGINE_START_TIMEOUT_SECONDS,
    EngineMonitor,
)
from src.optimizer.domain.ports.out.library import IOptimizedLibrary

logger = logging.getLogger(__name__)

# Intervalo de polling (2 segundos, como legacy)
POLL_INTERVAL = 2.0
# Espera máxima a que el motor asigne el proceso
PROCESS_ID_TIMEOUT = ENGINE_START_TIMEOUT_SECONDS + 30
# Respuestas "proceso desconocido" seguidas antes de dar el trabajo por fallido
MAX_CONSECUTIVE_API_FAILURES = 10  # ~20 segundos
# Errores de red o del servidor seguidos: margen para reiniciar ffmpeg-api
MAX_CONSECUTIVE_TRANSIENT_ERRORS = 150  # ~5 minutos


class MonitorOptimization:
    def __init__(
        self,
        queue: IOptimizationQueue,
        engine: IOptimizerAPI,
        library: IOptimizedLibrary,
        new_client: Callable[[], EngineMonitor],
        guard: JobGuard,
    ):
        self._queue = queue
        self._engine = engine
        self._library = library
        self._new_client = new_client
        self._guard = guard

    def run(self, job_id: str) -> None:
        process_id = self._wait_for_process_id(job_id)
        if process_id is None:
            return
        # Cliente propio del hilo: el del motor no es seguro entre hilos
        client = self._new_client()
        try:
            self._poll(job_id, process_id, client)
        finally:
            client.close()

    def cancel_in_engine(self, process_id: str) -> None:
        try:
            self._engine.cancel_optimization(process_id)
            logger.info("Cancelado en el motor: process_id=%s", process_id)
        except Exception as exc:
            logger.warning(
                "Error cancelando process_id=%s: %s", process_id, exc, exc_info=True
            )

    def _wait_for_process_id(self, job_id: str) -> str | None:
        deadline = time.time() + PROCESS_ID_TIMEOUT
        while time.time() < deadline:
            job = self._guard.in_progress(job_id)
            if job is None:
                return None
            if job.api_process_id:
                return job.api_process_id
            time.sleep(0.5)

        with self._guard.lock:
            job = self._guard.in_progress(job_id)
            if job:
                job.set_error("Timeout esperando respuesta de ffmpeg-api-prod")
                self._queue.update_job(job)
        return None

    def _poll(self, job_id: str, process_id: str, client: EngineMonitor) -> None:
        unknown = errors = 0
        while True:
            try:
                status = client.get_status(process_id)
            except Exception as exc:
                logger.warning("Error consultando %s: %s", job_id, exc, exc_info=True)
                status = None
                errors += 1
            else:
                errors = 0
                # Proceso desconocido (p. ej. ffmpeg-api reiniciada)
                unknown = 0 if status else unknown + 1

            try:
                if self._record(job_id, process_id, status, unknown, errors):
                    return
            except Exception:
                # Un fallo de BD no puede dejar el trabajo sin monitor.
                logger.exception("No se pudo registrar el estado de %s", job_id)
            time.sleep(POLL_INTERVAL)

    def _record(
        self,
        job_id: str,
        process_id: str,
        status: dict | None,
        unknown: int,
        errors: int,
    ) -> bool:
        """Persiste un sondeo. True si el monitor debe terminar."""
        completed = status is not None and status.get("status") in ("completed", "done")
        lost = unknown >= MAX_CONSECUTIVE_API_FAILURES
        unreachable = errors >= MAX_CONSECUTIVE_TRANSIENT_ERRORS
        with self._guard.lock:
            job = self._monitored_job(job_id, process_id)
            if job is None:
                return True
            if lost or unreachable:
                job.set_error(
                    "ffmpeg-api-prod inalcanzable: proceso de optimización muerto"
                )
                self._queue.update_job(job)
            elif not completed:
                return status is not None and self._apply(job, status)
            else:
                self._guard.finalizing.add(job_id)

        if completed:
            self._finalize(job_id, process_id)
        elif unreachable:
            # Puede seguir codificando: evitar un proceso huérfano.
            self.cancel_in_engine(process_id)
        return True

    def _monitored_job(self, job_id: str, process_id: str) -> OptimizationJob | None:
        job = self._guard.in_progress(job_id)
        return job if job and job.api_process_id == process_id else None

    def _apply(self, job: OptimizationJob, status: dict) -> bool:
        """Persiste un estado no completado. True si el trabajo ha terminado."""
        state = status.get("status", "running")
        job.update_progress(status.get("progress", 0))
        # ffmpeg-api solo calcula el ETA en marcha: conservar el último
        job.eta = status.get("eta_seconds") or job.eta

        if state in ("error", "failed"):
            job.set_error(status.get("error", "Error desconocido en FFmpeg"))
        elif state == "cancelled":
            job.update_status("cancelled")
        else:
            job.update_status("running")
            job.error_message = None
        self._queue.update_job(job)
        return job.status != "running"

    def _finalize(self, job_id: str, process_id: str) -> None:
        """Completa el trabajo solo si el archivo llega a la biblioteca.

        El movimiento puede copiar varios GB, así que se hace sin el lock.
        """
        try:
            job = self._queue.get_status(job_id)
            path = job.output_path if job else None
            moved = not path or self._library.publish(path)
            with self._guard.lock:
                job = self._monitored_job(job_id, process_id)
                if job is None:
                    return
                job.eta = 0
                if moved:
                    job.update_progress(100)
                    job.complete(job.output_path)
                else:
                    job.set_error(
                        "No se pudo mover el archivo a la biblioteca "
                        f"(destino: {job.output_path})"
                    )
                self._queue.update_job(job)
            logger.info("Optimización finalizada %s: %s", job_id, job.status)
        finally:
            self._guard.finalizing.discard(job_id)

"""Caso de uso: cerrar una optimización completada.

Al cerrar:
1. Se registra la entrada en la tabla de historial con los datos del job.
2. Se purgan los rastros de la descarga (torrent + originales en /downloads).
3. Se elimina la fila del job de `optimization_jobs`.

Nunca se toca la película optimizada en la biblioteca (MOVIES_FOLDER).
"""

import logging
import os
import uuid
from datetime import UTC, datetime

from src.download.domain.ports.out import IDownloadedFilesRemover, ITorrentClient
from src.optimizer.domain.models import OptimizationHistoryEntry, OptimizationJob
from src.optimizer.domain.ports.out import (
    IOptimizationHistoryRepository,
    IOptimizationJobRepository,
)

ACTIVE_JOB_STATUSES = frozenset({"queued", "started", "running"})


class CloseOptimizationJobUseCase:
    def __init__(
        self,
        job_repo: IOptimizationJobRepository,
        history_repo: IOptimizationHistoryRepository,
        torrent_client: ITorrentClient,
        files_remover: IDownloadedFilesRemover,
    ):
        self._job_repo = job_repo
        self._history_repo = history_repo
        self._torrent_client = torrent_client
        self._files_remover = files_remover
        self._logger = logging.getLogger(__name__)

    def execute(self, job_id: str) -> dict:
        job = self._job_repo.get_by_id(job_id)
        if job is None:
            raise ValueError(f"Trabajo de optimización no encontrado: {job_id}")

        if job.status in ACTIVE_JOB_STATUSES:
            raise ValueError(f"No se puede cerrar un trabajo en estado '{job.status}'")

        entry = self._build_entry(job)
        self._history_repo.add(entry)

        files_removed = self._purge_download_traces(job)
        self._job_repo.delete(job_id)

        return {
            "ok": True,
            "history_id": entry.id,
            "files_removed": files_removed,
        }

    def _build_entry(self, job: OptimizationJob) -> OptimizationHistoryEntry:
        started = job.started_at or job.created_at
        ended = job.completed_at or datetime.now(UTC)
        duration = None
        if started and ended:
            try:
                duration = int((ended - started).total_seconds())
            except Exception:
                duration = None

        output_file = job.result_file_path or job.output_path
        output_filename = os.path.basename(output_file) if output_file else None
        movie_name = job.filename or output_filename or str(job.movie_id)

        file_size = self._file_size(output_file) if output_file else None
        original_size = self._file_size(job.input_path) if job.input_path else None
        compression_ratio = None
        if file_size and original_size and original_size > 0:
            compression_ratio = round((1 - file_size / original_size) * 100, 2)

        return OptimizationHistoryEntry(
            id=str(uuid.uuid4()),
            job_id=str(job.id),
            status=job.status or "completed",
            created_at=job.created_at or datetime.now(UTC),
            torrent_id=str(job.torrent_id) if job.torrent_id else None,
            torrent_name=movie_name,
            movie_name=movie_name,
            category=job.category,
            input_file=job.input_path,
            output_file=output_file,
            output_filename=output_filename,
            profile=job.profile,
            optimization_start=started,
            optimization_end=ended,
            optimization_duration_seconds=duration,
            error_message=job.error_message,
            file_size_bytes=file_size,
            original_size_bytes=original_size,
            compression_ratio=compression_ratio,
        )

    def _purge_download_traces(self, job: OptimizationJob) -> int:
        removed = 0
        torrent_id = job.torrent_id
        if torrent_id:
            try:
                tid = int(torrent_id)
            except (TypeError, ValueError):
                tid = None
            if tid is not None:
                try:
                    torrent = self._torrent_client.get_torrent(tid)
                except Exception:
                    torrent = None
                    self._logger.warning(
                        "No se pudo obtener torrent %s al cerrar job %s",
                        tid,
                        job.id,
                        exc_info=True,
                    )
                try:
                    self._torrent_client.remove_torrent(tid, delete_files=True)
                except Exception:
                    self._logger.warning(
                        "No se pudo eliminar torrent %s al cerrar job %s",
                        tid,
                        job.id,
                        exc_info=True,
                    )
                if torrent and torrent.files:
                    removed = len(
                        self._files_remover.remove(
                            torrent.download_dir or "", torrent.files
                        )
                    )
        return removed

    @staticmethod
    def _file_size(path: str | None) -> int | None:
        if not path:
            return None
        try:
            if os.path.exists(path):
                return os.path.getsize(path)
        except OSError:
            return None
        return None

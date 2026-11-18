"""Caso de uso: eliminar una descarga sin dejar rastros.

Una descarga deja tres tipos de restos:

1. El torrent en Transmission y sus archivos descargados.
2. Las filas de ``optimization_jobs`` asociadas al torrent.
3. Copias optimizadas en la biblioteca. Estas **no se tocan**: una vez que la
   película vive en ``MOVIES_FOLDER/<categoría>`` es contenido del catálogo.

El caso de uso cancela primero los jobs activos para que ffmpeg deje de
escribir y después borra el torrent con sus archivos.
"""
from typing import List, Optional

from src.download.domain.models import Torrent
from src.download.domain.ports.out import (
    IDownloadedFilesRemover,
    IDownloadTraceRepository,
    ITorrentClient,
)

ACTIVE_JOB_STATUSES = frozenset({"queued", "started", "running"})


class PurgeDownloadUseCase:
    """Purga completa de una descarga."""

    def __init__(
        self,
        client: ITorrentClient,
        traces: IDownloadTraceRepository,
        files_remover: IDownloadedFilesRemover,
    ):
        self._client = client
        self._traces = traces
        self._files_remover = files_remover

    def execute(self, torrent_id: int, delete_files: bool = True) -> dict:
        torrent: Optional[Torrent] = self._client.get_torrent(torrent_id)

        traces = self._traces.list_by_torrent(
            str(torrent_id), torrent.name if torrent else None
        )

        cancelled = 0
        for trace in traces:
            if trace.status in ACTIVE_JOB_STATUSES and self._traces.cancel(trace.id):
                cancelled += 1

        jobs_removed = self._traces.delete_many([trace.id for trace in traces])

        torrent_removed = self._client.remove_torrent(
            torrent_id, delete_files=delete_files
        )

        removed_files: List[str] = []
        if delete_files and torrent and torrent.files:
            removed_files = self._files_remover.remove(
                torrent.download_dir or "", torrent.files
            )

        return {
            "ok": True,
            "torrent_removed": torrent_removed,
            "files_removed": len(removed_files),
            "jobs_cancelled": cancelled,
            "jobs_removed": jobs_removed,
        }

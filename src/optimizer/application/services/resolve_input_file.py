"""Decide qué fichero se va a optimizar."""

import logging

from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out.input_files import IInputFiles, TorrentFiles

logger = logging.getLogger(__name__)


class ResolveInputFile:
    """Entrada declarada, si no Transmission y, en último caso, el nombre.

    El frontend puede enviar la carpeta del torrent; ffmpeg necesita el vídeo.
    """

    def __init__(self, files: IInputFiles, torrents: TorrentFiles | None = None):
        self._files = files
        self._torrents = torrents

    def execute(self, job: OptimizationJob) -> str | None:
        if self._files.is_file(job.input_path):
            return job.input_path
        if job.input_path:
            logger.warning(
                "Job %s: la entrada no es un fichero válido (%s)",
                job.id,
                job.input_path,
            )
        path = self._from_torrent(job) or self._from_name(job)
        if path is None:
            logger.warning(
                "Job %s: no se pudo resolver la entrada (torrent_id=%s, filename=%s)",
                job.id,
                job.torrent_id,
                job.filename,
            )
        else:
            logger.info("Job %s: entrada resuelta: %s", job.id, path)
        return path

    def _from_torrent(self, job: OptimizationJob) -> str | None:
        torrent_id = self._torrent_id(job)
        if torrent_id is None or self._torrents is None:
            return None
        torrent = self._torrents.get_torrent(torrent_id)
        if not torrent:
            logger.warning("Job %s: Transmission no conoce %s", job.id, torrent_id)
            return None
        return self._torrents.get_torrent_file_path(torrent_id, torrent.name)

    def _from_name(self, job: OptimizationJob) -> str | None:
        return self._files.find_by_name(job.filename) if job.filename else None

    @staticmethod
    def _torrent_id(job: OptimizationJob) -> int | None:
        if not job.torrent_id:
            return None
        try:
            return int(job.torrent_id) or None
        except (ValueError, TypeError):
            logger.warning("Job %s: torrent_id no numérico: %s", job.id, job.torrent_id)
            return None

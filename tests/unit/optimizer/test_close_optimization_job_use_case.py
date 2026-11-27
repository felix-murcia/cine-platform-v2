"""Tests unitarios para CloseOptimizationJobUseCase."""
import os
from unittest.mock import MagicMock

import pytest

from src.shared.exceptions import NotFoundException
from src.download.domain.models import Torrent
from src.download.domain.ports.out import IDownloadedFilesRemover, ITorrentClient
from src.optimizer.application.use_cases.close_optimization_job import (
    CloseOptimizationJobUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import (
    IOptimizationHistoryRepository,
    IOptimizationJobRepository,
)
from src.shared.kernel.unit_of_work import UnitOfWork
from src.shared.adapters.local_file_system import LocalFileSystem


def _job(status="completed", torrent_id="7"):
    job = OptimizationJob(
        movie_id="movie-1",
        status=status,
        profile="balanced",
        torrent_id=torrent_id,
        filename="Sinners.2025.mkv",
        input_path="/downloads/complete/Sinners/Sinners.mkv",
        output_path="/media/movies/terror/Sinners-(2025)-optimized.mp4",
        result_file_path="/media/movies/terror/Sinners-(2025)-optimized.mp4",
        category="terror",
    )
    job.id = "job-1"
    return job


def _mock_uow(job):
    """Crea un mock de UnitOfWork con repositorios configurados."""
    job_repo = MagicMock(spec=IOptimizationJobRepository)
    job_repo.get_by_id.return_value = job
    job_repo.delete = MagicMock()

    history_repo = MagicMock(spec=IOptimizationHistoryRepository)
    history_repo.add.side_effect = lambda e: e

    torrent_client = MagicMock(spec=ITorrentClient)
    torrent_client.get_torrent.return_value = Torrent(
        id=7,
        name="Sinners",
        files=[{"name": "Sinners/Sinners.mkv"}],
        download_dir="/downloads/complete",
    )
    torrent_client.remove_torrent.return_value = True

    remover = MagicMock(spec=IDownloadedFilesRemover)
    remover.remove.return_value = ["/downloads/complete/Sinners/Sinners.mkv"]

    uow = MagicMock(spec=UnitOfWork)
    uow.optimization_jobs = job_repo
    uow.optimization_history = history_repo
    uow.commit = MagicMock()
    uow.rollback = MagicMock()
    uow.flush = MagicMock()

    return uow, job_repo, history_repo, torrent_client, remover


class TestCloseOptimizationJobUseCase:
    def test_archiva_en_historial_purga_descarga_y_borra_job(self):
        job = _job()
        uow, job_repo, history_repo, torrent_client, remover = _mock_uow(job)

        result = CloseOptimizationJobUseCase(
            uow=uow,
            torrent_client=torrent_client,
            files_remover=remover, files=LocalFileSystem()).execute("job-1")

        history_repo.add.assert_called_once()
        entry = history_repo.add.call_args[0][0]
        assert entry.job_id == "job-1"
        assert entry.status == "completed"
        assert entry.output_file == job.result_file_path
        assert entry.torrent_name == job.filename
        torrent_client.remove_torrent.assert_called_once_with(7, delete_files=True)
        remover.remove.assert_called_once()
        job_repo.delete.assert_called_once_with("job-1")
        uow.commit.assert_called_once()
        assert result["ok"] is True
        assert result["files_removed"] == 1
        assert "history_id" in result

    def test_rechaza_job_activo(self):
        job = _job(status="running")
        uow, job_repo, history_repo, torrent_client, remover = _mock_uow(job)

        with pytest.raises(ValueError):
            CloseOptimizationJobUseCase(
                uow=uow,
                torrent_client=torrent_client,
                files_remover=remover, files=LocalFileSystem()).execute("job-1")

        history_repo.add.assert_not_called()
        job_repo.delete.assert_not_called()
        uow.commit.assert_not_called()

    def test_job_inexistente(self):
        job = None
        uow, job_repo, history_repo, torrent_client, remover = _mock_uow(job)
        job_repo.get_by_id.return_value = None

        with pytest.raises(NotFoundException):
            CloseOptimizationJobUseCase(
                uow=uow,
                torrent_client=torrent_client,
                files_remover=remover, files=LocalFileSystem()).execute("nope")

    def test_sin_torrent_id_no_purga_descarga(self):
        job = _job(torrent_id=None)
        uow, job_repo, history_repo, torrent_client, remover = _mock_uow(job)

        result = CloseOptimizationJobUseCase(
            uow=uow,
            torrent_client=torrent_client,
            files_remover=remover, files=LocalFileSystem()).execute("job-1")

        torrent_client.remove_torrent.assert_not_called()
        remover.remove.assert_not_called()
        assert result["files_removed"] == 0
        history_repo.add.assert_called_once()
        job_repo.delete.assert_called_once_with("job-1")
        uow.commit.assert_called_once()

    def test_confirma_la_transaccion_antes_de_los_efectos_externos(self):
        uow, _, _, torrent_client, remover = _mock_uow(_job())
        calls = []
        uow.commit.side_effect = lambda: calls.append("commit")
        torrent_client.remove_torrent.side_effect = lambda *a, **k: calls.append("torrent")
        remover.remove.side_effect = lambda *a: calls.append("files") or []

        CloseOptimizationJobUseCase(uow, torrent_client, remover, files=LocalFileSystem()).execute("job-1")

        assert calls == ["commit", "torrent", "files"]

    def test_si_falla_el_commit_no_hay_efectos_externos(self):
        uow, _, _, torrent_client, remover = _mock_uow(_job())
        uow.commit.side_effect = RuntimeError("commit")

        with pytest.raises(RuntimeError):
            CloseOptimizationJobUseCase(uow, torrent_client, remover, files=LocalFileSystem()).execute("job-1")

        torrent_client.remove_torrent.assert_not_called()
        remover.remove.assert_not_called()

    def test_tolera_un_fallo_al_purgar_ficheros(self):
        uow, _, _, torrent_client, remover = _mock_uow(_job())
        remover.remove.side_effect = OSError("disco")

        result = CloseOptimizationJobUseCase(uow, torrent_client, remover, files=LocalFileSystem()).execute(
            "job-1"
        )

        assert result["ok"] is True
        assert result["files_removed"] == 0

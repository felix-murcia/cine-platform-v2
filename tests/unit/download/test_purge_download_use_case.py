"""Tests para PurgeDownloadUseCase: eliminar una descarga no deja rastros."""
from unittest.mock import MagicMock

from src.shared.kernel.download_traces import OptimizationTrace
from src.download.domain.models import Torrent
from src.shared.kernel.download_traces import IDownloadTraceRepository
from src.download.domain.ports.out import IDownloadedFilesRemover, ITorrentClient


def _build(torrent=None):
    client = MagicMock(spec=ITorrentClient)
    client.get_torrent.return_value = torrent
    client.remove_torrent.return_value = True
    traces = MagicMock(spec=IDownloadTraceRepository)
    traces.list_by_torrent.return_value = []
    traces.cancel.return_value = True
    traces.delete_many.return_value = 0
    files = MagicMock(spec=IDownloadedFilesRemover)
    files.remove.return_value = []
    return client, traces, files


def _torrent() -> Torrent:
    return Torrent(
        id=7,
        name="The.Matrix.1999.1080p",
        files=[{"name": "The.Matrix.1999.1080p.mkv", "length": 100}],
        download_dir="/downloads/complete",
    )


class TestPurgeDownloadUseCase:
    def test_cancela_job_activo_y_borra_sus_rastros(self):
        from src.download.application.use_cases.purge_download import (
            PurgeDownloadUseCase,
        )

        client, traces, files = _build(_torrent())
        traces.list_by_torrent.return_value = [
            OptimizationTrace(id="job-1", status="running", torrent_id="7")
        ]
        traces.delete_many.return_value = 1
        files.remove.return_value = ["/downloads/complete/x.mkv"]

        result = PurgeDownloadUseCase(client, traces, files).execute(7)

        traces.cancel.assert_called_once_with("job-1")
        traces.delete_many.assert_called_once_with(["job-1"])
        client.remove_torrent.assert_called_once_with(7, delete_files=True)
        files.remove.assert_called_once_with(
            "/downloads/complete", [{"name": "The.Matrix.1999.1080p.mkv", "length": 100}]
        )
        assert result == {
            "ok": True,
            "torrent_removed": True,
            "files_removed": 1,
            "jobs_cancelled": 1,
            "jobs_removed": 1,
        }

    def test_no_cancela_jobs_terminados_pero_borra_sus_filas(self):
        from src.download.application.use_cases.purge_download import (
            PurgeDownloadUseCase,
        )

        client, traces, files = _build(_torrent())
        traces.list_by_torrent.return_value = [
            OptimizationTrace(id="job-1", status="completed", torrent_id="7"),
            OptimizationTrace(id="job-2", status="failed", torrent_id="7"),
        ]
        traces.delete_many.return_value = 2

        result = PurgeDownloadUseCase(client, traces, files).execute(7)

        traces.cancel.assert_not_called()
        traces.delete_many.assert_called_once_with(["job-1", "job-2"])
        assert result["jobs_cancelled"] == 0
        assert result["jobs_removed"] == 2

    def test_torrent_inexistente_purga_solo_los_rastros(self):
        from src.download.application.use_cases.purge_download import (
            PurgeDownloadUseCase,
        )

        client, traces, files = _build(None)
        traces.list_by_torrent.return_value = [
            OptimizationTrace(id="job-1", status="queued", torrent_id="7")
        ]
        traces.delete_many.return_value = 1

        result = PurgeDownloadUseCase(client, traces, files).execute(7)

        traces.list_by_torrent.assert_called_once_with("7", None)
        client.remove_torrent.assert_called_once_with(7, delete_files=True)
        files.remove.assert_not_called()
        assert result["torrent_removed"] is True
        assert result["files_removed"] == 0

    def test_busca_rastros_por_nombre_cuando_el_job_no_tiene_torrent_id(self):
        from src.download.application.use_cases.purge_download import (
            PurgeDownloadUseCase,
        )

        client, traces, files = _build(_torrent())

        PurgeDownloadUseCase(client, traces, files).execute(7)

        traces.list_by_torrent.assert_called_once_with(
            "7", "The.Matrix.1999.1080p"
        )

    def test_sin_delete_files_no_toca_el_sistema_de_archivos(self):
        from src.download.application.use_cases.purge_download import (
            PurgeDownloadUseCase,
        )

        client, traces, files = _build(_torrent())

        result = PurgeDownloadUseCase(client, traces, files).execute(
            7, delete_files=False
        )

        client.remove_torrent.assert_called_once_with(7, delete_files=False)
        files.remove.assert_not_called()
        assert result["files_removed"] == 0

    def test_torrent_sin_archivos_no_llama_al_removedor(self):
        from src.download.application.use_cases.purge_download import (
            PurgeDownloadUseCase,
        )

        torrent = Torrent(id=7, name="x", files=[], download_dir="/downloads")
        client, traces, files = _build(torrent)

        PurgeDownloadUseCase(client, traces, files).execute(7)

        files.remove.assert_not_called()

"""Test del endpoint de purga de una descarga."""
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.bootstrap.exception_handlers import register_domain_exception_handlers
from src.download.adapters.incoming.download import router as download_router
from src.download.adapters.outgoing.transmission_client import TransmissionError
from src.shared.kernel.download_traces import OptimizationTrace
from src.download.domain.models import Torrent
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(download_router)
    register_domain_exception_handlers(app)
    return app


def _client(torrent=None):
    client = MagicMock()
    client.get_torrent.return_value = torrent
    client.remove_torrent.return_value = True
    return client


def _traces(jobs=None):
    traces = MagicMock()
    traces.list_by_torrent.return_value = jobs or []
    traces.cancel.return_value = True
    traces.delete_many.return_value = len(jobs or [])
    return traces


def _remover():
    remover = MagicMock()
    remover.remove.return_value = ["/downloads/complete/Movie.mkv"]
    return remover


def test_delete_torrent_purga_torrent_y_rastros():
    torrent = Torrent(
        id=7,
        name="Movie.mkv",
        files=[{"name": "Movie.mkv"}],
        download_dir="/downloads/complete",
    )
    client, traces, remover = _client(torrent), _traces(
        [OptimizationTrace(id="job-1", status="completed", torrent_id="7")]
    ), _remover()

    with patch(
        "src.download.adapters.incoming.download.torrent_client", return_value=client
    ), patch(
        "src.download.adapters.incoming.download.download_trace_repository",
        return_value=traces,
    ), patch(
        "src.download.adapters.incoming.download.downloaded_files_remover",
        return_value=remover,
    ):
        resp = TestClient(_build_app()).delete("/downloads/torrents/7")

    assert resp.status_code == 200
    assert resp.json() == {
        "ok": True,
        "torrent_removed": True,
        "files_removed": 1,
        "jobs_cancelled": 0,
        "jobs_removed": 1,
    }
    client.remove_torrent.assert_called_once_with(7, delete_files=True)
    traces.delete_many.assert_called_once_with(["job-1"])


def test_delete_torrent_con_transmission_caido_devuelve_502():
    client = _client()
    client.get_torrent.side_effect = TransmissionError("connection refused")

    with patch(
        "src.download.adapters.incoming.download.torrent_client", return_value=client
    ), patch(
        "src.download.adapters.incoming.download.download_trace_repository",
        return_value=_traces(),
    ), patch(
        "src.download.adapters.incoming.download.downloaded_files_remover",
        return_value=_remover(),
    ):
        resp = TestClient(_build_app()).delete("/downloads/torrents/7")

    assert resp.status_code == 502
    assert "Transmission" in resp.json()["detail"]

"""Tests E2E para las rutas de descargas en API v1"""
import pytest
from unittest.mock import MagicMock

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def download_client(client):
    """TestClient con torrent_client mockeado en download.py"""
    from unittest.mock import patch, MagicMock
    from src.download.domain.models import Torrent

    mock_torrent_client = MagicMock()
    mock_torrent = MagicMock(spec=Torrent)
    mock_torrent.id = 1
    mock_torrent.name = "Test Torrent"
    mock_torrent.hash_string = "hash1"
    mock_torrent.status = 4
    mock_torrent.progress = 0.5
    mock_torrent.size_when_done = 1000
    mock_torrent.downloaded_ever = 500
    mock_torrent.upload_ratio = 1.0
    mock_torrent.rate_upload = 100
    mock_torrent.rate_download = 200
    mock_torrent.eta = 0
    mock_torrent.added_date = 1000000
    mock_torrent.done_date = 2000000
    mock_torrent.magnet_link = "magnet:?xt=hash1"
    mock_torrent.files = [{"name": "f.mkv", "size": 1000}]
    mock_torrent.category = "Acción"
    mock_torrent.download_dir = "/descargas"
    mock_torrent.to_dict.return_value = {
        "id": 1,
        "name": "Test Torrent",
        "hash_string": "hash1",
        "status": 4,
        "progress": 0.5,
        "size_when_done": 1000,
        "downloaded_ever": 500,
        "upload_ratio": 1.0,
        "rate_upload": 100,
        "rate_download": 200,
        "eta": 0,
        "added_date": 1000000,
        "done_date": 2000000,
        "magnet_link": "magnet:?xt=hash1",
        "files": [{"name": "f.mkv", "size": 1000}],
        "category": "Acción",
        "download_dir": "/descargas",
    }
    mock_torrent_client.get_torrents.return_value = [mock_torrent]
    mock_torrent_client.add_torrent.return_value = {
        "id": 42,
        "name": "New Torrent",
        "hash": "hash42",
        "category": "Acción",
        "download_dir": "/descargas",
    }
    mock_torrent_client.remove_torrent.return_value = True
    mock_torrent_client.get_torrent.return_value = mock_torrent
    mock_torrent_client.stop_torrent.return_value = True
    mock_torrent_client.start_torrent.return_value = True

    # El borrador de ficheros se sustituye: nunca se toca el disco real.
    with patch("src.download.adapters.incoming.download.torrent_client", return_value=mock_torrent_client), patch(
        "src.download.adapters.incoming.download.downloaded_files_remover"
    ) as remover:
        remover.return_value.remove.return_value = []
        yield client, mock_torrent_client


def test_list_torrents(download_client):
    client, mock_torrent_client = download_client
    resp = client.get("/api/v1/downloads/torrents")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["name"] == "Test Torrent"
    mock_torrent_client.get_torrents.assert_called_once_with(ids=None)


def test_list_torrents_by_ids(download_client):
    client, mock_torrent_client = download_client
    resp = client.get("/api/v1/downloads/torrents?ids=1,2")
    assert resp.status_code == 200
    mock_torrent_client.get_torrents.assert_called_once_with(ids=[1, 2])


def test_add_torrent(download_client):
    client, mock_torrent_client = download_client
    resp = client.post(
        "/api/v1/downloads/torrents",
        json={"source": "magnet:?xt=urn:btih:hash42", "category": "Acción"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["id"] == 42
    mock_torrent_client.add_torrent.assert_called_once_with(
        source="magnet:?xt=urn:btih:hash42",
        category="Acción",
        download_dir=None,
        paused=False,
    )


def test_add_torrent_empty_source_raises_422(download_client):
    client, _ = download_client
    resp = client.post(
        "/api/v1/downloads/torrents", json={"source": "", "category": "Acción"}
    )
    assert resp.status_code == 422
    assert "source" in resp.text.lower()


def test_add_torrent_invalid_source_raises_422(download_client):
    client, _ = download_client
    resp = client.post(
        "/api/v1/downloads/torrents",
        json={"source": "no-es-un-magnet-ni-url", "category": "Acción"},
    )
    assert resp.status_code == 422


def test_stop_torrent(download_client):
    client, mock_torrent_client = download_client
    resp = client.post("/api/v1/downloads/torrents/3/stop")
    assert resp.status_code == 200
    assert resp.json()["ok"] is True
    mock_torrent_client.stop_torrent.assert_called_once_with(torrent_id=3)


def test_start_torrent(download_client):
    client, mock_torrent_client = download_client
    resp = client.post("/api/v1/downloads/torrents/3/start")
    assert resp.status_code == 200
    assert resp.json()["ok"] is True
    mock_torrent_client.start_torrent.assert_called_once_with(torrent_id=3)


def test_remove_torrent(download_client):
    client, mock_torrent_client = download_client
    resp = client.delete("/api/v1/downloads/torrents/3?delete_files=false")
    assert resp.status_code == 200
    assert resp.json()["ok"] is True
    mock_torrent_client.remove_torrent.assert_called_once_with(3, delete_files=False)


def test_remove_torrent_with_delete_files(download_client):
    client, mock_torrent_client = download_client
    resp = client.delete("/api/v1/downloads/torrents/3?delete_files=true")
    assert resp.status_code == 200
    mock_torrent_client.remove_torrent.assert_called_once_with(3, delete_files=True)


def test_add_torrent_transmission_error_devuelve_502(download_client):
    client, mock_torrent_client = download_client
    from src.download.adapters.outgoing.transmission_client import TransmissionError
    mock_torrent_client.add_torrent.side_effect = TransmissionError(
        "unrecognized info", status_code=500
    )
    resp = client.post(
        "/api/v1/downloads/torrents",
        json={"source": "magnet:?xt=urn:btih:hash42", "category": "Acción"},
    )
    assert resp.status_code == 502
    assert "Transmission" in resp.text

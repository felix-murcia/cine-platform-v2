"""Tests E2E para GET /api/v1/downloads/torrents (filtro por status) y POST /api/v1/downloads/check-availability."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.download.domain.models import Torrent

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _make_torrent(tid, name, hash_string, status, progress, rate_upload, rate_download):
    return Torrent(
        id=tid,
        name=name,
        hash_string=hash_string,
        status=status,
        progress=progress,
        rate_upload=rate_upload,
        rate_download=rate_download,
    )


@pytest.fixture
def downloads_client():
    """TestClient con torrent_client mockeado en download.py."""
    mock_client = MagicMock()
    mock_client.get_torrents.return_value = [
        _make_torrent(1, "Activo 1", "hash_active_1", "downloading", 0.5, 100, 50),
        _make_torrent(2, "Activo 2", "hash_active_2", "seeding", 0.8, 200, 10),
        _make_torrent(3, "Completado 1", "hash_done_1", "seeding", 1.0, 50, 0),
        _make_torrent(4, "Detenido", "hash_stopped", "stopped", 0.3, 0, 0),
    ]

    with patch("src.download.adapters.incoming.download.torrent_client", return_value=mock_client):
        from server import app
        yield TestClient(app), mock_client


def test_get_torrents_status_active(downloads_client):
    client, mock_client = downloads_client
    resp = client.get("/api/v1/downloads/torrents?status=active")
    assert resp.status_code == 200
    data = resp.json()
    hashes = {t["hash"] for t in data}
    assert hashes == {"hash_active_1", "hash_active_2"}
    mock_client.get_torrents.assert_called_once_with(ids=None)


def test_get_torrents_status_completed(downloads_client):
    client, _ = downloads_client
    resp = client.get("/api/v1/downloads/torrents?status=completed")
    assert resp.status_code == 200
    data = resp.json()
    hashes = {t["hash"] for t in data}
    assert hashes == {"hash_done_1"}


def test_get_torrents_status_all(downloads_client):
    client, _ = downloads_client
    resp = client.get("/api/v1/downloads/torrents?status=all")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 4


def test_get_torrents_status_default_is_all(downloads_client):
    client, _ = downloads_client
    resp = client.get("/api/v1/downloads/torrents")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 4


def test_post_check_availability(downloads_client):
    client, mock_client = downloads_client
    resp = client.post(
        "/api/v1/downloads/check-availability",
        json={"hashes": ["hash_active_1", "hash_done_1", "hash_inexistente"]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "hash_active_1" in data["available"]  # rate_upload > 0
    assert "hash_done_1" in data["available"]  # rate_upload > 0
    assert "hash_inexistente" in data["unavailable"]


def test_post_check_availability_body_vacio(downloads_client):
    client, _ = downloads_client
    resp = client.post("/api/v1/downloads/check-availability", json={"hashes": []})
    assert resp.status_code == 200
    data = resp.json()
    assert data == {"available": [], "unavailable": []}

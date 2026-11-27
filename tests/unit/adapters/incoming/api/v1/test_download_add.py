"""Tests del endpoint de añadir torrent (URL/magnet/torrent_content)."""

from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.download.adapters.incoming.download import router as download_router
from src.download.domain.models import Torrent
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(download_router)
    return app


def _client():
    client = MagicMock()
    client.add_torrent.return_value = {
        "id": 1,
        "name": "t",
        "hash": "h",
        "category": "c",
        "download_dir": "d",
    }
    return client


def test_post_add_torrent_con_torrent_content():
    """torrent_content (base64 metainfo) permite añadir .torrent por contenido."""

    with patch(
        "src.download.adapters.incoming.download.torrent_client", return_value=_client()
    ):
        resp = TestClient(_build_app()).post(
            "/downloads/torrents", json={"torrent_content": "BASE64==", "category": "Películas"}
        )

    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "downloading"


def test_post_add_torrent_source_magnet():
    """source magnet sigue funcionando."""

    with patch(
        "src.download.adapters.incoming.download.torrent_client", return_value=_client()
    ):
        resp = TestClient(_build_app()).post(
            "/downloads/torrents", json={"source": "magnet:?xt=urn:btih:abc", "category": "Películas"}
        )

    assert resp.status_code == 201


def test_post_add_torrent_source_invalido():
    """source vacio o sin esquema magnet:/http devuelve 422."""

    with patch("src.download.adapters.incoming.download.torrent_client", return_value=_client()):
        resp = TestClient(_build_app()).post("/downloads/torrents", json={"source": "ftp://invalid"})

    assert resp.status_code == 422

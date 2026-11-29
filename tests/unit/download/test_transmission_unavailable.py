"""Hallazgo 89: sin Transmission las rutas responden 502, no 500."""

from unittest.mock import patch

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.bootstrap.exception_handlers import register_domain_exception_handlers
from src.download.adapters.incoming.download import router
from src.download.adapters.outgoing.transmission_client import (
    TransmissionClientAdapter,
)
from src.download.domain.exceptions import DownloadClientError

MODULE = "src.download.adapters.outgoing.transmission_client"


def _unconfigured() -> TransmissionClientAdapter:
    with patch(f"{MODULE}.TRANSMISSION_URL", None):
        return TransmissionClientAdapter()


def test_sin_url_configurada_avisa_de_que_falta():
    with pytest.raises(DownloadClientError, match="TRANSMISSION_URL"):
        _unconfigured().get_torrents()


def test_transmission_inaccesible_no_publica_la_url():
    client = TransmissionClientAdapter(url="http://localhost:1")
    error = httpx.ConnectError("fallo en http://usuario:secreta@localhost:1")

    with (
        patch.object(client._client, "post", side_effect=error),
        pytest.raises(DownloadClientError) as raised,
    ):
        client.get_torrents()

    assert "secreta" not in raised.value.message


@pytest.mark.usefixtures("sesion_admin")
@pytest.mark.parametrize(
    "method,path,body",
    [
        ("get", "/downloads/torrents", None),
        ("post", "/downloads/torrents/1/stop", None),
        ("post", "/downloads/torrents/1/start", None),
        ("post", "/downloads/check-availability", {"hashes": ["a"]}),
    ],
)
def test_las_rutas_responden_502(method, path, body):
    app = FastAPI()
    app.include_router(router)
    register_domain_exception_handlers(app)

    with (
        patch(f"{MODULE}.TRANSMISSION_URL", None),
        patch(
            "src.download.adapters.incoming.download.torrent_client",
            TransmissionClientAdapter,
        ),
    ):
        response = TestClient(app).request(method.upper(), path, json=body)

    assert response.status_code == 502
    assert "Transmission no disponible" in response.json()["detail"]

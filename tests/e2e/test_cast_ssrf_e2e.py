"""C-06: cast solo habla con dispositivos descubiertos por el servidor."""

from unittest.mock import patch

import pytest
from src.player.adapters.incoming import cast
from src.player.adapters.outgoing.cast import dlna
from src.player.application.use_cases.casting import DeviceRegistry

pytestmark = pytest.mark.usefixtures("sesion_admin")

DLNA = "http://192.168.1.20:8000/AVTransport"
STREAM = "/api/v1/stream/movie/1?token=t"


@pytest.fixture(autouse=True)
def dispositivos(monkeypatch):
    for name, found in (
        ("dlna_devices", [{"av_control_url": DLNA}]),
        ("chromecast_devices", [{"host": "192.168.1.30", "port": 8009}]),
    ):
        registry = DeviceRegistry(lambda found=found: found)
        registry.list()
        monkeypatch.setattr(cast, name, lambda registry=registry: registry)
    monkeypatch.setattr(cast, "CAST_PUBLIC_BASE_URL", "http://192.168.1.10:5003")


def test_dlna_rechaza_destino_no_descubierto(client):
    body = {"av_control_url": "http://postgres:5432/", "stream_url": STREAM}

    with patch.object(dlna.requests, "post") as post:
        response = client.post("/api/v1/cast/play", json=body)

    assert response.status_code == 403
    post.assert_not_called()


def test_dlna_admite_dispositivo_descubierto(client):
    body = {"av_control_url": DLNA, "stream_url": STREAM}

    with patch.object(dlna.requests, "post") as post:
        post.return_value.ok = True
        response = client.post("/api/v1/cast/play", json=body)

    assert response.status_code == 200


@pytest.mark.parametrize(
    "host,port", [("redis", 6379), ("192.168.1.30", 22), ("127.0.0.1", 8009)]
)
def test_chromecast_rechaza_destino_no_descubierto(client, host, port):
    body = {"host": host, "port": port, "stream_url": STREAM}

    with patch("pychromecast.Chromecast") as chromecast:
        response = client.post("/api/v1/cast/chromecast/play", json=body)

    assert response.status_code == 403
    chromecast.assert_not_called()


def test_chromecast_admite_dispositivo_descubierto(client):
    body = {"host": "192.168.1.30", "port": 8009, "stream_url": STREAM}

    with patch("pychromecast.Chromecast") as chromecast:
        response = client.post("/api/v1/cast/chromecast/play", json=body)

    assert response.status_code == 200, response.text
    destino = chromecast.call_args.kwargs["cast_info"]
    assert (destino.host, destino.port) == ("192.168.1.30", 8009)
    # Sin límite, la librería reintenta indefinidamente en un hilo.
    assert chromecast.call_args.kwargs["tries"] == 1


def test_chromecast_libera_la_conexion(client):
    body = {"host": "192.168.1.30", "port": 8009, "stream_url": STREAM}

    with patch("pychromecast.Chromecast") as chromecast:
        client.post("/api/v1/cast/chromecast/play", json=body)

    chromecast.return_value.disconnect.assert_called_once()


def test_rechaza_una_url_ajena_hacia_un_dispositivo_descubierto(client):
    body = {"av_control_url": DLNA, "stream_url": "http://evil.example/v.mp4"}

    with patch.object(dlna.requests, "post") as post:
        response = client.post("/api/v1/cast/play", json=body)

    assert response.status_code == 403
    post.assert_not_called()


@pytest.mark.parametrize(
    "ruta,body",
    [
        ("stop", {"av_control_url": "http://postgres:5432/"}),
        ("chromecast/stop", {"host": "redis", "port": 6379}),
    ],
)
def test_detener_rechaza_destino_no_descubierto(client, ruta, body):
    response = client.post(f"/api/v1/cast/{ruta}", json=body)

    assert response.status_code == 403

"""estimate admite las rutas tal y como las ven el backend y ffmpeg-api."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("sesion_admin")

URL = "/api/v1/optimizer/estimate"


@pytest.fixture
def client_y_encoder():
    encoder = MagicMock()
    encoder.estimate_size.return_value = 10
    with patch(
        "src.optimizer.adapters.incoming.optimizer.encoder_service",
        return_value=encoder,
    ):
        from server import app

        yield TestClient(app), encoder


@pytest.mark.parametrize(
    "ruta", ["/shared/input/a/b.mkv", "/downloads/a/b.mkv"]
)
def test_el_motor_recibe_la_ruta_de_su_volumen(client_y_encoder, ruta):
    client, encoder = client_y_encoder

    response = client.post(URL, json={"file_path": ruta})

    assert response.status_code == 200
    assert response.json()["file_path"] == "/downloads/a/b.mkv"
    encoder.estimate_size.assert_called_once_with("/shared/input/a/b.mkv", "balanced")


@pytest.mark.parametrize(
    "ruta", ["/shared/input/../../etc/passwd", "/shared/otra/a.mkv"]
)
def test_fuera_del_volumen_compartido_se_rechaza(client_y_encoder, ruta):
    client, _ = client_y_encoder

    assert client.post(URL, json={"file_path": ruta}).status_code == 422

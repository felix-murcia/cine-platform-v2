"""Tests E2E para POST /api/v1/optimizer/optimize-torrent/file."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from server import app

pytestmark = pytest.mark.usefixtures("sesion_admin")

URL = "/api/v1/optimizer/optimize-torrent/file"


def _post(existe: bool):
    with patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ) as cola, patch(
        "src.optimizer.adapters.incoming.optimizer.torrent_optimizer_service"
    ) as servicio, patch(
        "src.optimizer.adapters.incoming.optimizer.os.path.isfile", return_value=existe
    ):
        cola.return_value.enqueue.side_effect = lambda job: job
        cola.return_value.get_status.side_effect = lambda _id: (
            cola.return_value.enqueue.call_args.args[0]
        )
        respuesta = TestClient(app).post(URL, json={"file_path": "/downloads/in.mkv"})
    return respuesta, servicio.return_value


def test_post_optimize_file_lanza_el_trabajo():
    respuesta, servicio = _post(existe=True)

    assert respuesta.status_code == 200
    servicio.start_optimization.assert_called_once_with(respuesta.json()["id"])


def test_post_optimize_file_inexistente_retorna_422():
    respuesta, servicio = _post(existe=False)

    assert respuesta.status_code == 422
    servicio.start_optimization.assert_not_called()

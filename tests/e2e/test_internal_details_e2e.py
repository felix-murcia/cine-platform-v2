"""M-10 y M-14: las respuestas no exponen excepciones ni rutas del servidor."""

from unittest.mock import patch

import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")

SECRETO = "/srv/interno: password=x"


def test_categorias_no_incluyen_la_ruta_del_servidor(client, tmp_path):
    (tmp_path / "accion").mkdir()

    with patch("src.download.adapters.incoming.download.MOVIES_FOLDER", str(tmp_path)):
        response = client.get("/api/v1/downloads/categories")

    assert response.json() == [{"name": "accion"}]


def test_error_al_reintentar_no_expone_la_excepcion(client):
    with (
        patch("src.optimizer.adapters.incoming.optimizer.optimization_queue") as queue,
        patch("src.optimizer.adapters.incoming.optimizer.torrent_optimizer_service"),
        patch(
            "src.optimizer.application.use_cases.retry_optimization_job."
            "ProcessOptimizationJobUseCase"
        ) as use_case,
    ):
        queue.return_value.get_status.return_value.status = "failed"
        use_case.return_value.execute.side_effect = RuntimeError(SECRETO)
        response = client.post("/api/v1/optimizer/retry/1")

    assert response.status_code == 400
    assert SECRETO not in response.text


def test_error_de_chromecast_no_expone_la_excepcion(client, monkeypatch):
    from src.player.adapters.incoming import cast
    from src.player.application.use_cases.casting import DeviceRegistry

    registry = DeviceRegistry(lambda: [{"host": "192.168.1.30", "port": 8009}])
    registry.list()
    monkeypatch.setattr(cast, "chromecast_devices", lambda: registry)

    with patch("pychromecast.get_chromecast_from_host", side_effect=RuntimeError(SECRETO)):
        response = client.post(
            "/api/v1/cast/chromecast/play", json={"host": "192.168.1.30", "stream_url": "/api/v1/stream/movie/1"}
        )

    assert response.status_code == 502
    assert SECRETO not in response.text

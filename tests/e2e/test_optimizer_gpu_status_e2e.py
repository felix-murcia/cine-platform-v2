"""Tests E2E para GET /api/v1/optimizer/optimize-torrent/gpu-status."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app


def _client():
    return TestClient(app)


def test_get_gpu_status_devuelve_disponible():
    with patch(
        "adapters.incoming.api.v1.optimizer.encoder_service"
    ) as mock_encoder:
        mock_encoder.return_value.gpu_available.return_value = True
        resp = _client().get("/api/v1/optimizer/optimize-torrent/gpu-status")
    assert resp.status_code == 200
    assert resp.json() == {"gpu_available": True}


def test_get_gpu_status_devuelve_no_disponible():
    with patch(
        "adapters.incoming.api.v1.optimizer.encoder_service"
    ) as mock_encoder:
        mock_encoder.return_value.gpu_available.return_value = False
        resp = _client().get("/api/v1/optimizer/optimize-torrent/gpu-status")
    assert resp.status_code == 200
    assert resp.json() == {"gpu_available": False}

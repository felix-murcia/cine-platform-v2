"""Tests E2E para GET /api/v1/optimizer/optimize-torrent/gpu-status."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _client():
    return TestClient(app)


def test_get_gpu_status_devuelve_disponible():
    with patch(
        "src.optimizer.adapters.incoming.optimizer.encoder_service"
    ) as mock_encoder:
        mock_encoder.return_value.gpu_available.return_value = {
            "success": True,
            "gpu_available": True,
            "gpu_name": "NVIDIA GeForce GTX 960M",
        }
        resp = _client().get("/api/v1/optimizer/optimize-torrent/gpu-status")
    assert resp.status_code == 200
    assert resp.json() == {
        "success": True,
        "gpu_available": True,
        "gpu_name": "NVIDIA GeForce GTX 960M",
    }


def test_get_gpu_status_devuelve_no_disponible():
    with patch(
        "src.optimizer.adapters.incoming.optimizer.encoder_service"
    ) as mock_encoder:
        mock_encoder.return_value.gpu_available.return_value = {
            "success": True,
            "gpu_available": False,
            "gpu_name": None,
        }
        resp = _client().get("/api/v1/optimizer/optimize-torrent/gpu-status")
    assert resp.status_code == 200
    assert resp.json() == {
        "success": True,
        "gpu_available": False,
        "gpu_name": None,
    }

"""Tests E2E para POST /api/v1/optimizer/optimize-torrent/file."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from src.optimizer.domain.models import OptimizationJob
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _client():
    return TestClient(app)


def test_post_optimize_file_encola_y_completa():
    job = OptimizationJob(movie_id="movie-1", status="queued", profile="balanced")
    with patch(
        "adapters.incoming.api.v1.optimizer.optimization_queue"
    ) as mock_queue, patch(
        "adapters.incoming.api.v1.optimizer.encoder_service"
    ) as mock_encoder:
        mock_queue.return_value.enqueue.return_value = job
        mock_encoder.return_value.encode.return_value = {
            "ok": True,
            "output_path": "/downloads/in.mkv.optimized",
        }
        resp = _client().post(
            "/api/v1/optimizer/optimize-torrent/file",
            json={"file_path": "/downloads/in.mkv", "profile": "balanced"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["result_file_path"] == "/downloads/in.mkv.optimized"
    mock_encoder.return_value.encode.assert_called_once_with(
        "/downloads/in.mkv", "/downloads/in.mkv.optimized", "balanced"
    )


def test_post_optimize_file_encoder_falla_marca_error():
    job = OptimizationJob(movie_id="movie-1", status="queued", profile="balanced")
    with patch(
        "adapters.incoming.api.v1.optimizer.optimization_queue"
    ) as mock_queue, patch(
        "adapters.incoming.api.v1.optimizer.encoder_service"
    ) as mock_encoder:
        mock_queue.return_value.enqueue.return_value = job
        mock_encoder.return_value.encode.return_value = {
            "ok": False,
            "error": "codec no soportado",
        }
        resp = _client().post(
            "/api/v1/optimizer/optimize-torrent/file",
            json={"file_path": "/downloads/in.mkv"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "failed"
    assert "codec no soportado" in data["error"]

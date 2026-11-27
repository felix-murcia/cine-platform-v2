"""Tests E2E para GET /api/v1/optimizer/optimize-torrent/status/{job_id}."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from src.optimizer.domain.models import OptimizationJob
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _client():
    return TestClient(app)


def test_get_status_devuelve_estado_y_progreso():
    job = OptimizationJob(movie_id="movie-1", status="started", profile="balanced")
    job.update_progress(60.0)
    with patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.get_status.return_value = job
        resp = _client().get(
            "/api/v1/optimizer/optimize-torrent/status/" + str(job.id)
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == str(job.id)
    assert data["status"] == "started"
    assert data["progress"] == 60.0


def test_get_status_job_inexistente_retorna_404():
    with patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.get_status.return_value = None
        resp = _client().get(
            "/api/v1/optimizer/optimize-torrent/status/00000000-0000-0000-0000-000000000000"
        )
    assert resp.status_code == 404

"""Tests E2E para GET /api/v1/optimizer/optimize-torrent/active."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from src.optimizer.domain.models import OptimizationJob
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _client():
    return TestClient(app)


def test_get_active_devuelve_jobs_activos():
    j1 = OptimizationJob(movie_id="m1", status="queued", profile="balanced")
    j2 = OptimizationJob(movie_id="m2", status="started", profile="fast")
    j2.update_progress(30.0)
    j3 = OptimizationJob(movie_id="m3", status="completed", profile="balanced")
    j3.update_progress(100.0)
    with patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.list_jobs.return_value = [j1, j2, j3]
        resp = _client().get("/api/v1/optimizer/optimize-torrent/active")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 2
    ids = {r["id"] for r in data}
    assert ids == {str(j1.id), str(j2.id)}
    for r in data:
        assert r["status"] in ("queued", "started")
        assert "progress" in r

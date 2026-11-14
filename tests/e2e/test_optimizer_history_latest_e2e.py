"""Tests E2E para GET /api/v1/optimization-history/latest (últimas 10)."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from src.optimizer.domain.models import OptimizationJob


def _client():
    return TestClient(app)


def _jobs(n=12):
    return [
        OptimizationJob(
            movie_id=f"m{i}", status="completed", profile="balanced"
        )
        for i in range(n)
    ]


def test_get_latest_devuelve_maximo_10():
    jobs = _jobs(12)
    with patch(
        "adapters.incoming.api.v1.optimizer_history.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.list_jobs.return_value = jobs
        resp = _client().get("/api/v1/optimization-history/latest")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 10

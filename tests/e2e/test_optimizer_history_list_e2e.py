"""Tests E2E para GET /api/v1/optimization-history/ (paginado)."""
from uuid import uuid4
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from src.optimizer.domain.models import OptimizationJob


def _client():
    return TestClient(app)


def _jobs(n=5):
    return [
        OptimizationJob(
            id=uuid4(), movie_id=f"m{i}", status="completed", profile="balanced"
        )
        for i in range(n)
    ]


def test_get_history_paginado_aplica_limit_offset():
    jobs = _jobs(5)
    with patch(
        "adapters.incoming.api.v1.optimizer_history.optimization_queue"
    ) as mock_queue:

        def fake_list(limit=None, offset=None):
            start = offset or 0
            end = start + limit if limit is not None else None
            return jobs[start:end]

        mock_queue.return_value.list_jobs.side_effect = fake_list
        resp = _client().get("/api/v1/optimization-history/?limit=2&offset=1")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]["movie_id"] == "m1"
    assert data[1]["movie_id"] == "m2"


def test_get_history_sin_parametros_devuelve_todo():
    jobs = _jobs(3)
    with patch(
        "adapters.incoming.api.v1.optimizer_history.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.list_jobs.return_value = jobs
        resp = _client().get("/api/v1/optimization-history/")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3

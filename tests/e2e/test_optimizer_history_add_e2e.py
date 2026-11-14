"""Tests E2E para POST /api/v1/optimization-history/add."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from src.optimizer.domain.models import OptimizationJob


def _client():
    return TestClient(app)


def test_post_add_anade_entrada_al_historial():
    job = OptimizationJob(
        movie_id="movie-1", status="completed", profile="high_quality"
    )
    job.update_progress(100.0)
    with patch(
        "adapters.incoming.api.v1.optimizer_history.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.enqueue.return_value = job
        resp = _client().post(
            "/api/v1/optimization-history/add",
            json={
                "movie_id": "movie-1",
                "status": "completed",
                "profile": "high_quality",
                "progress": 100.0,
            },
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["progress"] == 100.0
    assert data["profile"] == "high_quality"
    mock_queue.return_value.enqueue.assert_called_once()
    arg = mock_queue.return_value.enqueue.call_args[0][0]
    assert isinstance(arg, OptimizationJob)
    assert arg.movie_id == "movie-1"

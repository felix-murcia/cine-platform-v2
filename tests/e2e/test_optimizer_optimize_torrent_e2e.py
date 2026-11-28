"""Tests E2E para POST /api/v1/optimizer/optimize-torrent."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from src.optimizer.domain.models import OptimizationJob
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _client():
    return TestClient(app)


def _job(status="queued", profile="balanced", movie_id="3d4a9211-b6b7-5762-87fc-5426f3662be5"):
    return OptimizationJob(movie_id=movie_id, status=status, profile=profile)


def test_post_optimize_torrent_crea_job_encolado():
    job = _job()
    with patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.enqueue.return_value = job
        resp = _client().post(
            "/api/v1/optimizer/optimize-torrent",
            json={"movie_id": "3d4a9211-b6b7-5762-87fc-5426f3662be5", "profile": "balanced"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "queued"
    assert data["profile"] == "balanced"
    assert data["id"] == str(job.id)


def test_post_optimize_torrent_con_torrent_id():
    job = _job(profile="fast")
    with patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.enqueue.return_value = job
        resp = _client().post(
            "/api/v1/optimizer/optimize-torrent",
            json={"torrent_id": "torrent-9", "profile": "fast"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "queued"
    assert data["profile"] == "fast"


def test_post_optimize_torrent_sin_ids_retorna_400():
    with patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ):
        resp = _client().post(
            "/api/v1/optimizer/optimize-torrent",
            json={"profile": "balanced"},
        )
    assert resp.status_code == 400

"""Tests E2E para POST /api/v1/optimizer/cancel."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def optimizer_client():
    mock_queue = MagicMock()
    j1 = MagicMock(); j1.id = "job-1"; j1.status = "queued"
    j2 = MagicMock(); j2.id = "job-2"; j2.status = "completed"
    mock_queue.list_jobs.return_value = [j1, j2]
    mock_queue.cancel_job.return_value = True
    with patch(
        "adapters.incoming.api.v1.optimizer.encoder_service"
    ), patch(
        "adapters.incoming.api.v1.optimizer.optimization_queue", return_value=mock_queue
    ):
        from server import app
        yield TestClient(app), mock_queue


def test_post_cancel_cancela_job_activo(optimizer_client):
    client, mock_queue = optimizer_client
    resp = client.post("/api/v1/optimizer/cancel")
    assert resp.status_code == 200
    data = resp.json()
    assert data["canceled_job_id"] == "job-1"
    mock_queue.cancel_job.assert_called_once_with("job-1")


def test_post_cancel_sin_job_activo_retorna_404(optimizer_client):
    client, mock_queue = optimizer_client
    mock_queue.list_jobs.return_value = [MagicMock(status="completed")]
    resp = client.post("/api/v1/optimizer/cancel")
    assert resp.status_code == 404

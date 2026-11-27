"""Tests E2E para POST /api/v1/optimizer/cancel/{job_id}."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def optimizer_client():
    mock_service = MagicMock()
    mock_queue = MagicMock()
    with patch(
        "src.optimizer.adapters.incoming.optimizer.torrent_optimizer_service",
        return_value=mock_service,
    ), patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue", return_value=mock_queue
    ):
        from server import app
        yield TestClient(app), mock_service, mock_queue


def test_post_cancel_cancela_el_job_indicado(optimizer_client):
    client, service, _ = optimizer_client
    service.cancel_optimization.return_value = True
    resp = client.post("/api/v1/optimizer/cancel/job-1")
    assert resp.status_code == 200
    assert resp.json()["canceled_job_id"] == "job-1"
    service.cancel_optimization.assert_called_once_with("job-1")


def test_post_cancel_job_inexistente_retorna_404(optimizer_client):
    client, service, queue = optimizer_client
    service.cancel_optimization.return_value = False
    queue.get_status.return_value = None
    resp = client.post("/api/v1/optimizer/cancel/nope")
    assert resp.status_code == 404


def test_post_cancel_job_no_cancelable_retorna_400(optimizer_client):
    client, service, queue = optimizer_client
    service.cancel_optimization.return_value = False
    queue.get_status.return_value = MagicMock(status="completed")
    resp = client.post("/api/v1/optimizer/cancel/job-1")
    assert resp.status_code == 400

"""Tests E2E para GET /api/v1/optimizer/status."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def optimizer_client():
    mock_encoder = MagicMock()
    mock_encoder.check_health.return_value = True
    mock_queue = MagicMock()
    j1 = MagicMock(); j1.status = "queued"
    j2 = MagicMock(); j2.status = "started"
    j3 = MagicMock(); j3.status = "completed"
    mock_queue.list_jobs.return_value = [j1, j2, j3]
    with patch(
        "src.optimizer.adapters.incoming.optimizer.encoder_service", return_value=mock_encoder
    ), patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue", return_value=mock_queue
    ):
        from server import app
        yield TestClient(app), mock_encoder, mock_queue


def test_get_status_activo_con_jobs_en_cola(optimizer_client):
    client, _, _ = optimizer_client
    resp = client.get("/api/v1/optimizer/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["active"] is True
    assert data["encoder_healthy"] is True
    assert data["queued_jobs"] == 2


def test_get_status_inactivo_si_encoder_no_sano(optimizer_client):
    client, mock_encoder, mock_queue = optimizer_client
    mock_encoder.check_health.return_value = False
    mock_queue.list_jobs.return_value = []
    resp = client.get("/api/v1/optimizer/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["active"] is False
    assert data["queued_jobs"] == 0

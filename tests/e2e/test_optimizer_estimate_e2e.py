"""Tests E2E para POST /api/v1/optimizer/estimate."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def optimizer_client():
    mock_encoder = MagicMock()
    mock_encoder.estimate_size.return_value = 987654
    with patch(
        "src.optimizer.adapters.incoming.optimizer.encoder_service", return_value=mock_encoder
    ), patch("src.optimizer.adapters.incoming.optimizer.optimization_queue"):
        from server import app
        yield TestClient(app), mock_encoder


def test_post_estimate_devuelve_tamaño(optimizer_client):
    client, mock_encoder = optimizer_client
    resp = client.post(
        "/api/v1/optimizer/estimate",
        json={"file_path": "/downloads/video.mkv", "profile": "balanced"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["estimated_size"] == 987654
    mock_encoder.estimate_size.assert_called_once_with("/shared/input/video.mkv", "balanced")


def test_post_estimate_profile_predeterminado(optimizer_client):
    client, mock_encoder = optimizer_client
    client.post("/api/v1/optimizer/estimate", json={"file_path": "/downloads/video.mkv"})
    mock_encoder.estimate_size.assert_called_once_with("/shared/input/video.mkv", "balanced")


def test_post_estimate_sin_file_path_retorna_400(optimizer_client):
    client, _ = optimizer_client
    resp = client.post("/api/v1/optimizer/estimate", json={"profile": "balanced"})
    assert resp.status_code == 400

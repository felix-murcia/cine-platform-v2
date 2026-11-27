"""Tests E2E para GET /api/v1/optimizer/profiles."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def optimizer_client():
    with patch("src.optimizer.adapters.incoming.optimizer.encoder_service"), patch(
        "src.optimizer.adapters.incoming.optimizer.optimization_queue"
    ):
        from server import app
        yield TestClient(app)


def test_get_profiles_devuelve_cinco(optimizer_client):
    resp = optimizer_client.get("/api/v1/optimizer/profiles")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 5
    ids = {p["id"] for p in data}
    assert ids == {"ultra_fast", "fast", "balanced", "high_quality", "master"}
    for p in data:
        assert "name" in p
        assert "description" in p
        assert "parameters" in p
        assert "cq" in p["parameters"]
        assert "resolution" in p["parameters"]
        assert "preset" in p["parameters"]

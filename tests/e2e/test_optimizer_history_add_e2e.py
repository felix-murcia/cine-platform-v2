"""Tests E2E para POST /api/v1/optimization-history/add."""
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def test_post_add_anade_entrada_al_historial(client):
    resp = client.post(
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
    assert data["profile"] == "high_quality"
    assert data["movie_name"] == "movie-1"
    assert "id" in data

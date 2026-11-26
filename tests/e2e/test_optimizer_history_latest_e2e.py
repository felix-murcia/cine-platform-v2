"""Tests E2E para GET /api/v1/optimization-history/latest."""
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def test_get_latest_devuelve_maximo_10(client):
    for i in range(12):
        client.post(
            "/api/v1/optimization-history/add",
            json={"movie_id": f"m{i}", "status": "completed"},
        )

    resp = client.get("/api/v1/optimization-history/latest")

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 10

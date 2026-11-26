"""Tests E2E para GET /api/v1/optimization-history/ (paginado)."""
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def test_get_history_paginado_aplica_limit_offset(client):
    for i in range(5):
        client.post(
            "/api/v1/optimization-history/add",
            json={"movie_id": f"m{i}", "status": "completed"},
        )

    resp = client.get("/api/v1/optimization-history/?limit=2&offset=1")

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


def test_get_history_sin_parametros_devuelve_todo(client):
    for i in range(3):
        client.post(
            "/api/v1/optimization-history/add",
            json={"movie_id": f"m{i}", "status": "completed"},
        )

    resp = client.get("/api/v1/optimization-history/")

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3

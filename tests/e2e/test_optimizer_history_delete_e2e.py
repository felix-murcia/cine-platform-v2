"""Tests E2E para DELETE /api/v1/optimization-history/{id}."""
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def test_delete_history_entrada_existente_retorna_200(client):
    created = client.post(
        "/api/v1/optimization-history/add",
        json={"movie_id": "movie-1", "status": "completed"},
    ).json()

    resp = client.delete(f"/api/v1/optimization-history/{created['id']}")

    assert resp.status_code == 200
    assert resp.json() == {"deleted": True}


def test_delete_history_entrada_inexistente_retorna_404(client):
    resp = client.delete("/api/v1/optimization-history/no-existe")
    assert resp.status_code == 404

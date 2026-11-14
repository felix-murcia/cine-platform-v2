"""Tests E2E para DELETE /api/v1/optimization-history/{id}."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app


def _client():
    return TestClient(app)


def test_delete_history_entrada_existente_retorna_200():
    with patch(
        "adapters.incoming.api.v1.optimizer_history.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.delete.return_value = True
        resp = _client().delete("/api/v1/optimization-history/job-1")
    assert resp.status_code == 200
    assert resp.json() == {"deleted": True}


def test_delete_history_entrada_inexistente_retorna_404():
    with patch(
        "adapters.incoming.api.v1.optimizer_history.optimization_queue"
    ) as mock_queue:
        mock_queue.return_value.delete.return_value = False
        resp = _client().delete("/api/v1/optimization-history/no-existe")
    assert resp.status_code == 404

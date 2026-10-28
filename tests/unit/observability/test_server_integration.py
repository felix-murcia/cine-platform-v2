"""Tests de integracion del observabilidad en server.py."""
from fastapi.testclient import TestClient

from server import app


def test_server_has_metrics_endpoint():
    client = TestClient(app)
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "http_requests_total" in resp.text


def test_response_has_request_id_header():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert "x-request-id" in resp.headers
    assert resp.headers["x-request-id"]

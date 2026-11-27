"""Tests del middleware de observabilidad."""
import re

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.shared.adapters.observability_middleware import ObservabilityMiddleware
from src.shared.observability.metrics import generate_latest


def _make_app():
    app = FastAPI()
    app.add_middleware(ObservabilityMiddleware)

    @app.get("/test")
    def test_route():
        return {"ok": True}

    @app.get("/error")
    def error_route():
        raise ValueError("test error")

    return app


def test_middleware_generates_request_id_when_missing():
    app = _make_app()
    client = TestClient(app)
    resp = client.get("/test")
    assert resp.status_code == 200
    assert "x-request-id" in resp.headers
    assert resp.headers["x-request-id"]


def test_middleware_preserves_client_request_id():
    app = _make_app()
    client = TestClient(app)
    resp = client.get("/test", headers={"x-request-id": "client-req-1"})
    assert resp.headers["x-request-id"] == "client-req-1"


def test_middleware_records_request_metrics():
    app = _make_app()
    client = TestClient(app)
    client.get("/test")

    output = generate_latest().decode("utf-8")
    assert re.search(
        r'http_requests_total\{endpoint="/test",method="GET",status_code="200"\} \d+',
        output,
    )
    assert re.search(
        r'http_request_duration_seconds_count\{endpoint="/test",method="GET"\} \d+',
        output,
    )


def test_middleware_records_error_metrics():
    app = _make_app()
    client = TestClient(app)
    try:
        client.get("/error")
    except Exception:
        pass

    output = generate_latest().decode("utf-8")
    assert re.search(
        r'http_requests_errors_total\{endpoint="/error",method="GET",status_code="500"\} \d+',
        output,
    )

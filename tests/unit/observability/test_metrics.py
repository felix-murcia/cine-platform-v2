"""Tests de metricas Prometheus del modulo de observabilidad."""
def _label_set(metric):
    return set(metric._labelnames)


def test_http_requests_total_labels():
    from src.shared.observability.metrics import HTTP_REQUESTS_TOTAL
    assert _label_set(HTTP_REQUESTS_TOTAL) == {"method", "endpoint", "status_code"}


def test_http_request_duration_seconds_labels():
    from src.shared.observability.metrics import HTTP_REQUEST_DURATION_SECONDS
    assert _label_set(HTTP_REQUEST_DURATION_SECONDS) == {"method", "endpoint"}


def test_http_requests_errors_total_labels():
    from src.shared.observability.metrics import HTTP_REQUESTS_ERRORS_TOTAL
    assert _label_set(HTTP_REQUESTS_ERRORS_TOTAL) == {"method", "endpoint", "status_code"}


def test_http_requests_in_progress_labels():
    from src.shared.observability.metrics import HTTP_REQUESTS_IN_PROGRESS
    assert _label_set(HTTP_REQUESTS_IN_PROGRESS) == {"method", "endpoint"}


def test_generate_latest_returns_bytes():
    from src.shared.observability.metrics import generate_latest
    data = generate_latest()
    assert isinstance(data, bytes)

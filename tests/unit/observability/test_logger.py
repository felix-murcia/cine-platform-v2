"""Tests del logger estructurado con request/correlation ID."""
import json


def test_info_emits_json_with_request_id(capsys):
    from src.shared.observability.logger import (
        set_request_id,
        set_correlation_id,
        info,
    )
    set_request_id("req-123")
    set_correlation_id("corr-456")
    info("test message", extra_field="value")
    captured = capsys.readouterr()
    log = json.loads(captured.out.strip())
    assert log["request_id"] == "req-123"
    assert log["correlation_id"] == "corr-456"
    assert log["message"] == "test message"
    assert log["level"] == "INFO"
    assert log["extra_field"] == "value"
    assert "timestamp" in log


def test_error_includes_error_fields(capsys):
    from src.shared.observability.logger import set_request_id, error
    set_request_id("req-789")
    error(
        "something failed",
        error_type="ValueError",
        error_message="bad value",
        stack_trace="traceback here",
    )
    captured = capsys.readouterr()
    log = json.loads(captured.out.strip())
    assert log["request_id"] == "req-789"
    assert log["level"] == "ERROR"
    assert log["error_type"] == "ValueError"
    assert log["error_message"] == "bad value"
    assert log["stack_trace"] == "traceback here"

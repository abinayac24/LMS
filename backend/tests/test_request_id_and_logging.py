import json
import logging
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.logging import JsonFormatter, request_id_var
from app.core.middleware import resolve_request_id


def test_generates_request_id_when_absent(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    uuid.UUID(response.headers["X-Request-ID"])


def test_echoes_valid_inbound_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "abc-12345678"})
    assert response.headers["X-Request-ID"] == "abc-12345678"
    assert response.json()["meta"]["request_id"] == "abc-12345678"


@pytest.mark.parametrize("bad", ["short", "has space in it!!", "x" * 200, "a\nb-injected-line"])
def test_replaces_malformed_inbound_request_id(bad: str) -> None:
    resolved = resolve_request_id(bad)
    assert resolved != bad
    uuid.UUID(resolved)


def test_json_formatter_includes_request_id_and_fields() -> None:
    token = request_id_var.set("req-12345678")
    try:
        record = logging.LogRecord("t", logging.INFO, __file__, 1, "hello %s", ("world",), None)
        record.fields = {"status": 200}
        payload = json.loads(JsonFormatter().format(record))
    finally:
        request_id_var.reset(token)
    assert payload["message"] == "hello world"
    assert payload["request_id"] == "req-12345678"
    assert payload["status"] == 200
    assert payload["level"] == "INFO"


def test_request_is_logged_with_request_id(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="app.request"):
        client.get("/api/v1/health", headers={"X-Request-ID": "logtest-12345678"})
    record = next(r for r in caplog.records if r.name == "app.request")
    assert record.fields["status"] == 200  # type: ignore[attr-defined]
    assert record.fields["path"] == "/api/v1/health"  # type: ignore[attr-defined]

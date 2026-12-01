import pytest
from fastapi.testclient import TestClient


def test_openapi_served_under_api_v1(client: TestClient) -> None:
    response = client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    spec = response.json()
    assert "/api/v1/health" in spec["paths"]
    assert "/api/v1/health/ready" in spec["paths"]
    assert "ErrorEnvelope" in spec["components"]["schemas"]


def test_swagger_ui_served_under_api_v1(client: TestClient) -> None:
    assert client.get("/api/v1/docs").status_code == 200


def test_default_docs_paths_not_exposed(client: TestClient) -> None:
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/docs").status_code == 404


def test_readiness_ok(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.api.v1.health.check_database", lambda: True)
    monkeypatch.setattr("app.api.v1.health.check_redis", lambda: True)
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["data"]["components"] == {"database": "ok", "redis": "ok"}


def test_readiness_unavailable_hides_internals(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.api.v1.health.check_database", lambda: False)
    monkeypatch.setattr("app.api.v1.health.check_redis", lambda: True)
    response = client.get("/api/v1/health/ready")
    body = response.json()
    assert response.status_code == 503
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert {"component": "database", "status": "unavailable"} in body["error"]["details"]
    assert "localhost" not in response.text
    assert "postgresql" not in response.text


def test_real_checks_return_false_when_services_down() -> None:
    # Test env points at closed ports; checks must fail closed, not raise.
    from app.core.redis_client import check_redis
    from app.database.session import check_database

    assert check_database() is False
    assert check_redis() is False

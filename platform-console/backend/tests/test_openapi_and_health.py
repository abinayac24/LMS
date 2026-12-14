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


def test_real_checks_return_false_when_services_down(monkeypatch: pytest.MonkeyPatch) -> None:
    # Point both checks at a closed local port, whatever the environment (a developer container can
    # reach a real database); the checks must fail closed, not raise.
    from sqlalchemy import create_engine

    from app.core import redis_client
    from app.core.config import get_settings
    from app.core.redis_client import check_redis
    from app.database import session
    from app.database.session import check_database

    monkeypatch.setattr(
        session,
        "get_engine",
        lambda: create_engine(
            "postgresql+psycopg://nobody:nothing@127.0.0.1:1/none",
            connect_args={"connect_timeout": 1},
        ),
    )
    closed = get_settings().model_copy(update={"redis_url": "redis://127.0.0.1:1/0"})
    monkeypatch.setattr(redis_client, "get_settings", lambda: closed)

    assert check_database() is False
    assert check_redis() is False

from fastapi.testclient import TestClient


def test_success_envelope_shape(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    body = response.json()
    assert response.status_code == 200
    assert body["success"] is True
    assert body["message"]
    assert body["data"] == {"status": "ok"}
    assert body["meta"]["request_id"] == response.headers["X-Request-ID"]
    # Spec 5.5: non-paginated responses carry only request_id in meta (no null pagination keys).
    assert set(body["meta"]) == {"request_id"}
    assert set(body) == {"success", "message", "data", "meta"}


def test_app_error_uses_error_envelope(client: TestClient) -> None:
    response = client.get("/_test/app-error")
    body = response.json()
    assert response.status_code == 409
    assert body["success"] is False
    assert body["message"] == "Conflict happened"
    assert body["error"] == {"code": "CONFLICT_TEST", "details": [{"field": "x"}]}
    assert body["meta"]["request_id"] == response.headers["X-Request-ID"]


def test_unhandled_exception_does_not_leak_internals(client: TestClient) -> None:
    response = client.get("/_test/boom")
    text = response.text
    body = response.json()
    assert response.status_code == 500
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert body["success"] is False
    assert "super-secret" not in text
    assert "RuntimeError" not in text
    assert "Traceback" not in text
    assert body["meta"]["request_id"] == response.headers["X-Request-ID"]


def test_validation_error_is_enveloped_and_does_not_echo_input(client: TestClient) -> None:
    response = client.get("/_test/int/not-a-number-SECRETVALUE")
    body = response.json()
    assert response.status_code == 422
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"][0]["field"] == "value"
    assert "SECRETVALUE" not in response.text


def test_unknown_route_returns_error_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    body = response.json()
    assert response.status_code == 404
    assert body["success"] is False
    assert body["error"]["code"] == "NOT_FOUND"


def test_method_not_allowed_returns_error_envelope(client: TestClient) -> None:
    response = client.post("/api/v1/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"

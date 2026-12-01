from app.core.logging import redact_sensitive
from httpx import AsyncClient


async def test_liveness_envelope_and_correlation_id(client: AsyncClient) -> None:
    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"data": {"status": "ok"}, "meta": {}}
    assert r.headers["X-Correlation-Id"]


async def test_inbound_request_id_is_echoed_and_bad_ids_replaced(client: AsyncClient) -> None:
    r = await client.get("/api/v1/health", headers={"X-Request-Id": "abc-123"})
    assert r.headers["X-Correlation-Id"] == "abc-123"
    r = await client.get("/api/v1/health", headers={"X-Request-Id": "bad id with spaces!"})
    assert r.headers["X-Correlation-Id"] != "bad id with spaces!"


async def test_unknown_route_uses_error_envelope(client: AsyncClient) -> None:
    r = await client.get("/api/v1/nope")
    assert r.status_code == 404
    err = r.json()["error"]
    assert err["code"] == "NOT_FOUND"
    assert err["correlationId"] == r.headers["X-Correlation-Id"]
    assert err["details"] == []


async def test_security_headers_present(client: AsyncClient) -> None:
    r = await client.get("/api/v1/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in r.headers["Content-Security-Policy"]
    assert r.headers["Cache-Control"] == "no-store"


async def test_cors_allows_configured_origin_only(client: AsyncClient) -> None:
    ok = await client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    bad = await client.get("/api/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in bad.headers


async def test_rate_limit_applies_to_login_after_limit(client: AsyncClient) -> None:
    # The limiter sits in front of the route, so it applies before tenant/auth handling.
    statuses = [(await client.post("/api/v1/auth/login")).status_code for _ in range(5)]
    assert 429 not in statuses[:3]
    assert statuses[3:] == [429, 429]
    r = await client.post("/api/v1/auth/login")
    assert r.json()["error"]["code"] == "RATE_LIMITED"
    assert r.headers["Retry-After"] == "42"


async def test_rate_limit_ignores_other_paths(client: AsyncClient) -> None:
    for _ in range(10):
        assert (await client.get("/api/v1/health")).status_code == 200


def test_log_redaction_masks_sensitive_keys() -> None:
    out = redact_sensitive(
        None,
        "info",
        {"event": "x", "password": "p", "nested": {"refresh_token": "t", "ok": 1}, "path": "/a"},
    )
    assert out["password"] == "[REDACTED]"
    assert out["nested"] == {"refresh_token": "[REDACTED]", "ok": 1}
    assert out["path"] == "/a"

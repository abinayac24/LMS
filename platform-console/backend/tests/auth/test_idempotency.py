"""Idempotency keys: tenant- and actor-scoped, fingerprinted, release on failure, never store secrets."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.idempotency import (
    fingerprint,
    idempotency_key,
    idempotent,
    platform_scope,
    tenant_scope,
)
from app.core.redis_client import get_redis
from scripts import seed_test_tenants as s

KEY = "client-key-0001"
FP = fingerprint(email="a@example.test", role="x")


def test_the_first_call_proceeds_and_the_same_request_replays_the_stored_result(
    api: TestClient,
) -> None:
    rkey = platform_scope(s.USER_A1, KEY)
    with idempotent(rkey, FP) as slot:
        assert slot.replay is None
        slot.complete({"invitation_id": "abc"})
    with idempotent(rkey, FP) as again:
        assert again.replay == {"invitation_id": "abc"}


def test_the_same_key_with_a_different_request_is_refused(api: TestClient) -> None:
    rkey = platform_scope(s.USER_A1, KEY)
    with idempotent(rkey, FP) as slot:
        slot.complete({"invitation_id": "abc"})
    with pytest.raises(AppError) as info:
        idempotent(rkey, fingerprint(email="other@example.test", role="x"))
    assert (info.value.status_code, info.value.code) == (422, "IDEMPOTENCY_KEY_REUSED")


def test_a_second_request_while_the_first_is_running_is_refused(api: TestClient) -> None:
    rkey = platform_scope(s.USER_A1, KEY)
    with idempotent(rkey, FP):
        with pytest.raises(AppError) as info:
            idempotent(rkey, FP)
        assert (info.value.status_code, info.value.code) == (409, "IDEMPOTENCY_IN_PROGRESS")


def test_a_failed_operation_releases_the_key_so_the_client_can_retry(api: TestClient) -> None:
    rkey = platform_scope(s.USER_A1, KEY)
    with pytest.raises(RuntimeError), idempotent(rkey, FP):
        raise RuntimeError("boom")
    with idempotent(rkey, FP) as retry:
        assert retry.replay is None  # fresh: nothing was remembered from the failure
        retry.complete({"invitation_id": "second"})


def test_returning_without_completing_also_releases(api: TestClient) -> None:
    rkey = platform_scope(s.USER_A1, KEY)
    with idempotent(rkey, FP):
        pass
    with idempotent(rkey, FP) as retry:
        assert retry.replay is None


def test_the_same_client_key_never_collides_across_tenants_workspaces_or_actors(
    api: TestClient,
) -> None:
    scopes = [
        tenant_scope(s.ORG_A, s.WS_A1, s.USER_A1, KEY),
        tenant_scope(s.ORG_A, s.WS_A2, s.USER_A1, KEY),  # other workspace
        tenant_scope(s.ORG_A, s.WS_A1, s.USER_A2, KEY),  # other actor
        tenant_scope(s.ORG_B, s.WS_B1, s.USER_A1, KEY),  # other organization
        platform_scope(s.USER_A1, KEY),
    ]
    assert len(set(scopes)) == len(scopes)
    for index, rkey in enumerate(scopes):
        with idempotent(rkey, FP) as slot:
            assert slot.replay is None, rkey  # every scope starts fresh
            slot.complete({"n": str(index)})
    for index, rkey in enumerate(scopes):
        with idempotent(rkey, FP) as slot:
            assert slot.replay == {"n": str(index)}


def test_the_key_header_is_validated() -> None:
    assert idempotency_key("abcdefgh") == "abcdefgh"
    for bad in (None, "", "short", "has space in it", "x" * 129, "emoji-☃-key", "a/b/c/d/e/f"):
        with pytest.raises(AppError) as info:
            idempotency_key(bad)
        assert (info.value.status_code, info.value.code) == (400, "IDEMPOTENCY_KEY_REQUIRED")


def test_the_fingerprint_depends_on_content_not_on_ordering() -> None:
    assert fingerprint(a=1, b=2) == fingerprint(b=2, a=1)
    assert fingerprint(a=1, b=2) != fingerprint(a=1, b=3)


def test_results_expire_with_the_configured_ttl_and_hold_no_secret(api: TestClient) -> None:
    rkey = tenant_scope(s.ORG_A, s.WS_A1, s.USER_A1, f"ttl-{uuid.uuid4().hex}")
    with idempotent(rkey, FP) as slot:
        slot.complete({"invitation_id": "abc"})
    ttl = get_redis().ttl(rkey)
    assert 0 < ttl <= get_settings().idempotency_ttl_seconds
    stored = get_redis().get(rkey) or ""
    assert "token" not in stored and "password" not in stored and "@" not in stored


def test_idempotency_fails_closed_when_redis_is_down(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()
    with pytest.raises(AppError) as info:
        idempotent(platform_scope(s.USER_A1, KEY), FP)
    assert (info.value.status_code, info.value.code) == (503, "SERVICE_UNAVAILABLE")

"""Tenant rate limits and the denied-access audit trail, over real HTTP.

The audit rows are read back as the superuser (the app role cannot read them without a context).
Every refusal is one uniform message to the client; the audit row carries the real reason.
"""

import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app.core.config import get_settings
from app.core.redis_client import get_redis
from scripts import seed_test_tenants as s
from tests.auth.helpers import bearer, error_shape, new_request_id
from tests.auth.test_platform_actor import make_platform_user, platform_token
from tests.tenancy.conftest import ACCESS, DENIED, GATE_EDIT, PING

TokenFor = Callable[[uuid.UUID], str]
LIMITED = (429, "RATE_LIMITED", "Too many requests. Try again later.")
PERMISSION_DENIED = (403, "PERMISSION_DENIED", "You do not have permission to do this")
PLATFORM_DENIED = (403, "PLATFORM_ACCESS_DENIED", "Platform access denied")


def send(api: TestClient, token: str, path: str, request_id: str | None = None) -> Response:
    api.cookies.clear()
    headers = bearer(token)
    if request_id:
        headers["X-Request-ID"] = request_id
    response: Response = api.get(path, headers=headers)
    return response


def set_env(monkeypatch: pytest.MonkeyPatch, **values: int) -> None:
    for name, value in values.items():
        monkeypatch.setenv(f"AGNOHIRE_{name.upper()}", str(value))
    get_settings.cache_clear()


def events(conn: "psycopg.Connection[Any]", request_id: str) -> list[dict[str, Any]]:
    cur = conn.execute(
        "SELECT action, resource_type, resource_id, actor_user_id, organization_id, workspace_id,"
        " request_id, after_values FROM audit_events WHERE request_id = %s ORDER BY occurred_at",
        (request_id,),
    )
    columns = [c.name for c in cur.description or []]
    return [dict(zip(columns, row, strict=True)) for row in cur.fetchall()]


@pytest.fixture
def since(db_admin: "psycopg.Connection[Any]") -> datetime:
    """The database clock at test start: audit rows are append-only, so tests count only new ones."""
    row = db_admin.execute("SELECT clock_timestamp()").fetchone()
    assert row is not None
    moment: datetime = row[0]
    return moment


def events_by_actor(
    conn: "psycopg.Connection[Any]",
    actor: uuid.UUID,
    since: datetime,
    action: str = "auth.access_denied",
) -> list[dict[str, Any]]:
    cur = conn.execute(
        "SELECT resource_type, resource_id, organization_id, workspace_id, after_values"
        " FROM audit_events WHERE actor_user_id = %s AND action = %s AND occurred_at >= %s"
        " ORDER BY occurred_at",
        (actor, action, since),
    )
    columns = [c.name for c in cur.description or []]
    return [dict(zip(columns, row, strict=True)) for row in cur.fetchall()]


# ----------------------------------------- tenant limit ---------------------------------------


def test_a_member_is_limited_per_user_per_workspace(
    tenant_api: TestClient, token_for: TokenFor, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_env(monkeypatch, rate_limit_tenant_user=3)
    token = token_for(s.USER_MULTI)
    for _ in range(3):
        assert send(tenant_api, token, PING.format(s.WS_A1)).status_code == 200
    blocked = send(tenant_api, token, PING.format(s.WS_A1))
    assert error_shape(blocked) == LIMITED
    assert int(blocked.headers["retry-after"]) >= 1
    # Same person, other workspace: its own budget. Another user in A1: also its own.
    assert send(tenant_api, token, PING.format(s.WS_A2)).status_code == 200
    assert send(tenant_api, token_for(s.USER_A1), PING.format(s.WS_A1)).status_code == 200


def test_tenant_keys_carry_organization_workspace_and_user(
    tenant_api: TestClient, token_for: TokenFor
) -> None:
    assert send(tenant_api, token_for(s.USER_A1), PING.format(s.WS_A1)).status_code == 200
    keys = get_redis().keys("rl:org:*")
    assert keys == [f"rl:org:{s.ORG_A}:workspace:{s.WS_A1}:user:{s.USER_A1}:api"]


def test_a_refused_request_does_not_spend_the_tenants_budget(
    tenant_api: TestClient, token_for: TokenFor, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_env(monkeypatch, rate_limit_tenant_user=2)
    token = token_for(s.USER_A1)
    for _ in range(10):  # not a member of B1: refused, and never counted against anyone
        assert error_shape(send(tenant_api, token, PING.format(s.WS_B1))) == DENIED
    assert get_redis().keys("rl:org:*") == []
    for _ in range(2):
        assert send(tenant_api, token, PING.format(s.WS_A1)).status_code == 200


def test_the_tenant_limit_fails_open_when_redis_is_down(
    tenant_api: TestClient, token_for: TokenFor, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = token_for(s.USER_A1)  # logged in while Redis is up
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()
    assert send(tenant_api, token, PING.format(s.WS_A1)).status_code == 200


# ------------------------------------------ denied audit --------------------------------------


def test_a_workspace_refusal_is_audited_with_the_real_reason_and_a_uniform_answer(
    tenant_api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
) -> None:
    rid = new_request_id("deny-ws")
    response = send(tenant_api, token_for(s.USER_A1), ACCESS.format(s.WS_B1), rid)
    assert error_shape(response) == DENIED
    [event] = events(db_admin, rid)
    assert event["action"] == "auth.access_denied"
    assert (event["resource_type"], event["resource_id"]) == ("workspace", s.WS_B1)
    assert event["actor_user_id"] == s.USER_A1
    assert event["after_values"] == {"scope": "tenant", "reason": "no_membership"}
    # The workspace id is only a CLAIM: no organization/workspace column is filled from it.
    assert event["organization_id"] is None and event["workspace_id"] is None
    assert "@" not in str(event)


def test_each_real_reason_is_recorded_but_the_client_always_sees_the_same(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    token = token_for(s.USER_A1)
    seen = []
    cases = {
        "no_membership": None,
        "workspace_inactive": "UPDATE workspaces SET status = 'SUSPENDED' WHERE id = %s",
        "organization_inactive": "UPDATE organizations SET status = 'SUSPENDED' WHERE id = %s",
    }
    for reason, change in cases.items():
        if change == cases["workspace_inactive"]:
            db_admin.execute(change, (s.WS_A1,))  # type: ignore[arg-type]
        elif change == cases["organization_inactive"]:
            db_admin.execute("UPDATE workspaces SET status = 'ACTIVE'")
            db_admin.execute(change, (s.ORG_A,))  # type: ignore[arg-type]
        target = s.WS_B1 if change is None else s.WS_A1
        rid = new_request_id(reason.replace("_", "-")[:12])
        response = send(tenant_api, token, ACCESS.format(target), rid)
        seen.append(error_shape(response))
        [event] = events(db_admin, rid)
        assert event["after_values"]["reason"] == reason
    assert len(set(seen)) == 1 and seen[0] == DENIED


def test_repeated_refusals_do_not_flood_the_audit_table(
    tenant_api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    since: datetime,
) -> None:
    token = token_for(s.USER_A1)
    for _ in range(25):
        assert error_shape(send(tenant_api, token, ACCESS.format(s.WS_B1))) == DENIED
    rows = [r for r in events_by_actor(db_admin, s.USER_A1, since) if r["resource_id"] == s.WS_B1]
    assert len(rows) == 1
    # A different target or reason is a different event and is still recorded.
    assert error_shape(send(tenant_api, token, ACCESS.format(s.WS_A2))) == DENIED
    targets = {r["resource_id"] for r in events_by_actor(db_admin, s.USER_A1, since)}
    assert targets == {s.WS_B1, s.WS_A2}


def test_the_flood_window_ends(
    tenant_api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    monkeypatch: pytest.MonkeyPatch,
    since: datetime,
) -> None:
    import time

    set_env(monkeypatch, denied_audit_window_seconds=1)
    token = token_for(s.USER_A1)
    send(tenant_api, token, ACCESS.format(s.WS_B1))
    time.sleep(1.3)
    send(tenant_api, token, ACCESS.format(s.WS_B1))
    assert len(events_by_actor(db_admin, s.USER_A1, since)) == 2


def test_a_permission_refusal_is_audited_with_the_verified_organization_and_workspace(
    tenant_api: TestClient, token_for: TokenFor, db_admin: "psycopg.Connection[Any]"
) -> None:
    rid = new_request_id("deny-perm")
    response = send(tenant_api, token_for(s.USER_A1), GATE_EDIT.format(s.WS_A1), rid)
    assert error_shape(response) == PERMISSION_DENIED
    [event] = events(db_admin, rid)
    assert event["after_values"] == {
        "scope": "tenant",
        "reason": "no_permission",
        "permission": "courses.edit",
    }
    # These two ARE verified (they come from the proven context), so they are recorded.
    assert (event["organization_id"], event["workspace_id"]) == (s.ORG_A, s.WS_A1)
    assert "courses.edit" not in response.text  # the client is never told which permission


def test_a_platform_account_without_a_role_is_audited(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    email, user_id = make_platform_user(db_admin, password_hash)
    rid = new_request_id("deny-plat")
    response = send(api, platform_token(api, email), "/api/v1/platform/auth/me", rid)
    assert error_shape(response) == PLATFORM_DENIED
    [event] = events(db_admin, rid)
    assert event["actor_user_id"] == user_id
    assert event["after_values"] == {"scope": "platform", "reason": "no_active_platform_role"}


def test_a_platform_permission_refusal_is_audited(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str
) -> None:
    from typing import Annotated, cast

    from fastapi import APIRouter, Depends, FastAPI

    from app.authorization.dependencies import require_platform_permission
    from app.platform_admin.actor import PlatformActor

    router = APIRouter()

    @router.get("/_test/platform-gate")
    def gate(
        actor: Annotated[
            PlatformActor, Depends(require_platform_permission("role_assignment.create"))
        ],
    ) -> dict[str, str]:
        return {"user_id": str(actor.user_id)}

    cast(FastAPI, api.app).include_router(router)
    email, _ = make_platform_user(db_admin, password_hash, "platform_auditor")
    rid = new_request_id("deny-pperm")
    response = send(api, platform_token(api, email), "/_test/platform-gate", rid)
    assert error_shape(response) == PERMISSION_DENIED
    [event] = events(db_admin, rid)
    assert event["after_values"] == {
        "scope": "platform",
        "reason": "no_permission",
        "permission": "role_assignment.create",
    }


def test_the_flood_guard_failing_still_writes_the_event_and_the_request_still_gets_its_403(
    tenant_api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    token = token_for(s.USER_A1)
    monkeypatch.setenv("AGNOHIRE_REDIS_URL", "redis://localhost:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()
    rid = new_request_id("deny-down")
    assert error_shape(send(tenant_api, token, ACCESS.format(s.WS_B1), rid)) == DENIED
    assert len(events(db_admin, rid)) == 1


def test_an_audit_failure_never_turns_a_refusal_into_an_error(
    tenant_api: TestClient, token_for: TokenFor, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.audit.denied as denied

    def broken(*args: object, **kwargs: object) -> None:
        raise RuntimeError("audit database is down")

    monkeypatch.setattr(denied, "write_audit_event", broken)
    response = send(tenant_api, token_for(s.USER_A1), ACCESS.format(s.WS_B1))
    assert error_shape(response) == DENIED


def test_a_successful_request_writes_no_denied_event(
    tenant_api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    since: datetime,
) -> None:
    assert send(tenant_api, token_for(s.USER_A1), ACCESS.format(s.WS_A1)).status_code == 200
    assert events_by_actor(db_admin, s.USER_A1, since) == []


def test_a_tenant_token_refused_on_the_platform_surface_writes_nothing(
    tenant_api: TestClient,
    token_for: TokenFor,
    db_admin: "psycopg.Connection[Any]",
    since: datetime,
) -> None:
    # No principal is established, so there is no actor to attribute an event to.
    assert send(tenant_api, token_for(s.USER_A1), "/api/v1/platform/auth/me").status_code == 401
    assert events_by_actor(db_admin, s.USER_A1, since) == []

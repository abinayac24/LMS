"""The Dashboard: aggregate counts and service health (ADR-0040).

The database outlives each test and other tests add rows, so counts are asserted as DELTAS around a
change this test makes itself, never as absolute numbers.
"""

import signal
import uuid
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.redis_client import get_redis
from app.workers import runner
from tests.auth.helpers import error_shape
from tests.auth.test_platform_actor import make_platform_user, platform_token
from tests.platform_admin.conftest import RoleFactory
from tests.platform_admin.helpers import PERMISSION_DENIED, Admin, call, data_of, with_permissions

SUMMARY = "/api/v1/platform/dashboard/summary"
HEALTH = "/api/v1/platform/dashboard/health"
NOT_AUTHENTICATED = (401, "NOT_AUTHENTICATED", "Authentication required")
SUMMARY_SHAPE: dict[str, Any] = {
    "organizations": {"total", "active", "suspended"},
    "workspaces": {"total", "active"},
    "platform_users": {"total", "active", "suspended"},
    "pending_invitations": {"platform", "tenant"},
}
HEALTH_KEYS = {"api", "database", "redis", "worker", "checked_at"}
SERVICES = ("api", "database", "redis", "worker")


def viewer(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> Admin:
    return with_permissions(api, db_admin, password_hash, make_role, "dashboard.view")


def summary_of(api: TestClient, admin: Admin) -> dict[str, Any]:
    result: dict[str, Any] = data_of(call(api, "GET", SUMMARY, admin.token))
    return result


@pytest.fixture
def clear_heartbeat(api: TestClient) -> Iterator[None]:
    get_redis().delete(runner.HEARTBEAT_KEY)
    yield
    get_redis().delete(runner.HEARTBEAT_KEY)


# ----------------------------------------- who may call ---------------------------------------


@pytest.mark.parametrize("path", [SUMMARY, HEALTH])
def test_both_routes_need_authentication(api: TestClient, path: str) -> None:
    assert error_shape(call(api, "GET", path, None)) == NOT_AUTHENTICATED


@pytest.mark.parametrize("path", [SUMMARY, HEALTH])
def test_dashboard_view_is_required(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
    path: str,
) -> None:
    other = with_permissions(api, db_admin, password_hash, make_role, "user.view_all")
    assert error_shape(call(api, "GET", path, other.token)) == PERMISSION_DENIED
    allowed = viewer(api, db_admin, password_hash, make_role)
    assert call(api, "GET", path, allowed.token).status_code == 200


@pytest.mark.parametrize("path", [SUMMARY, HEALTH])
def test_an_account_with_no_role_is_refused(
    api: TestClient, db_admin: "psycopg.Connection[Any]", password_hash: str, path: str
) -> None:
    email, _ = make_platform_user(db_admin, password_hash)
    assert call(api, "GET", path, platform_token(api, email)).status_code == 403


# ------------------------------------------- summary ------------------------------------------


def test_summary_has_exactly_the_documented_shape_and_only_whole_numbers(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    data = summary_of(api, viewer(api, db_admin, password_hash, make_role))
    assert set(data) == {*SUMMARY_SHAPE, "active_platform_sessions"}
    for group, keys in SUMMARY_SHAPE.items():
        assert set(data[group]) == keys, group
    numbers = [
        *data["organizations"].values(),
        *data["workspaces"].values(),
        *data["platform_users"].values(),
        *data["pending_invitations"].values(),
        data["active_platform_sessions"],
    ]
    # Counts only: no names, codes, ids or other tenant detail can appear in the body.
    assert all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in numbers)


def test_organization_and_workspace_counts_follow_the_data_and_skip_deleted_rows(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    admin = viewer(api, db_admin, password_hash, make_role)
    before = summary_of(api, admin)
    tag = uuid.uuid4().hex[:8].upper()
    ids: list[uuid.UUID] = []
    try:
        for suffix, status in (("A", "ACTIVE"), ("S", "SUSPENDED"), ("D", "ACTIVE")):
            row = db_admin.execute(
                "INSERT INTO organizations (name, code, type, status, max_workspaces, billing_currency)"
                " VALUES (%s, %s, 'X', %s, 5, 'USD') RETURNING id",
                (f"Dash {tag}{suffix}", f"DB-{tag}{suffix}", status),
            ).fetchone()
            assert row is not None
            ids.append(row[0])
        active_org, suspended_org, deleted_org = ids
        db_admin.execute(
            "UPDATE organizations SET deleted_at = now() WHERE id = %s", (deleted_org,)
        )
        for org, status, code in (
            (active_org, "ACTIVE", "W1"),
            (active_org, "SUSPENDED", "W2"),
            (suspended_org, "ACTIVE", "W3"),
        ):
            db_admin.execute(
                "INSERT INTO workspaces (organization_id, name, code, status)"
                " VALUES (%s, 'W', %s, %s)",
                (org, code, status),
            )
        after = summary_of(api, admin)
    finally:
        db_admin.execute("DELETE FROM workspaces WHERE organization_id = ANY(%s)", (ids,))
        db_admin.execute("DELETE FROM organizations WHERE id = ANY(%s)", (ids,))

    def moved(group: str, key: str) -> int:
        return int(after[group][key]) - int(before[group][key])

    assert moved("organizations", "total") == 2  # the soft-deleted one is not counted
    assert moved("organizations", "active") == 1
    assert moved("organizations", "suspended") == 1
    assert moved("workspaces", "total") == 3
    assert moved("workspaces", "active") == 2


def test_platform_user_and_session_counts_follow_the_data(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    admin = viewer(api, db_admin, password_hash, make_role)
    before = summary_of(api, admin)
    email, user_id = make_platform_user(db_admin, password_hash)
    platform_token(api, email)  # signing in opens one more platform session
    after = summary_of(api, admin)
    assert after["platform_users"]["total"] == before["platform_users"]["total"] + 1
    assert after["platform_users"]["active"] == before["platform_users"]["active"] + 1
    assert after["active_platform_sessions"] == before["active_platform_sessions"] + 1

    db_admin.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = %s", (user_id,))
    db_admin.execute(
        "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'admin_revoked'"
        " WHERE user_id = %s",
        (user_id,),
    )
    ended = summary_of(api, admin)
    assert ended["platform_users"]["suspended"] == before["platform_users"]["suspended"] + 1
    assert ended["platform_users"]["active"] == before["platform_users"]["active"]
    assert ended["active_platform_sessions"] == before["active_platform_sessions"]


def test_tenant_sessions_are_not_counted_as_platform_sessions(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    admin = viewer(api, db_admin, password_hash, make_role)
    before = summary_of(api, admin)["active_platform_sessions"]
    row = db_admin.execute(
        "SELECT id FROM users WHERE account_type = 'TENANT' AND deleted_at IS NULL LIMIT 1"
    ).fetchone()
    if row is None:
        pytest.skip("the test database holds no tenant account")
    session_id = db_admin.execute(
        "INSERT INTO auth_sessions (user_id, audience, expires_at)"
        " VALUES (%s, 'tenant', now() + interval '1 day') RETURNING id",
        (row[0],),
    ).fetchone()
    assert session_id is not None
    try:
        assert summary_of(api, admin)["active_platform_sessions"] == before
    finally:
        db_admin.execute(
            "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'logout' WHERE id = %s",
            (session_id[0],),
        )


# ------------------------------------------- health -------------------------------------------


def test_health_reports_status_words_only(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
    clear_heartbeat: None,
) -> None:
    admin = viewer(api, db_admin, password_hash, make_role)
    response = call(api, "GET", HEALTH, admin.token)
    health = data_of(response)
    assert set(health) == HEALTH_KEYS
    assert all(health[name] in ("ok", "degraded", "down") for name in SERVICES)
    assert health["api"] == "ok" and health["database"] == "ok" and health["redis"] == "ok"
    # Nothing about the infrastructure: no host, port, version, error text or timing.
    text = response.text.lower()
    for leaked in ("postgres", "localhost", "6379", "5432", "traceback", "latency", "version"):
        assert leaked not in text, leaked


def test_the_worker_is_down_without_a_heartbeat_and_ok_with_one(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
    clear_heartbeat: None,
) -> None:
    admin = viewer(api, db_admin, password_hash, make_role)
    assert data_of(call(api, "GET", HEALTH, admin.token))["worker"] == "down"
    get_redis().set(runner.HEARTBEAT_KEY, "1", ex=runner.HEARTBEAT_TTL_SECONDS)
    assert data_of(call(api, "GET", HEALTH, admin.token))["worker"] == "ok"


def test_the_dashboard_and_the_worker_use_the_same_heartbeat_key() -> None:
    from app.platform_admin import dashboard

    assert runner.HEARTBEAT_KEY == "worker:heartbeat"
    assert dashboard.HEARTBEAT_KEY == runner.HEARTBEAT_KEY


@pytest.mark.parametrize(
    ("target", "service"),
    [
        ("app.platform_admin.dashboard.check_database", "database"),
        ("app.platform_admin.dashboard.check_redis", "redis"),
    ],
)
def test_a_failing_check_shows_down_and_never_fails_the_request(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
    target: str,
    service: str,
) -> None:
    admin = viewer(api, db_admin, password_hash, make_role)
    with patch(target, return_value=False):
        response = call(api, "GET", HEALTH, admin.token)
    assert response.status_code == 200
    assert data_of(response)[service] == "down"


def test_an_unreachable_redis_makes_the_worker_check_down_not_an_error(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
    make_role: RoleFactory,
) -> None:
    admin = viewer(api, db_admin, password_hash, make_role)
    with patch("app.platform_admin.dashboard.get_redis", side_effect=ConnectionError("boom")):
        response = call(api, "GET", HEALTH, admin.token)
    assert response.status_code == 200 and data_of(response)["worker"] == "down"
    assert "boom" not in response.text


# ----------------------------------------- the heartbeat --------------------------------------


@pytest.fixture
def keep_signal_handlers() -> Iterator[None]:
    """`run_forever` installs its own SIGINT/SIGTERM handlers; put ours back afterwards."""
    old = signal.getsignal(signal.SIGINT), signal.getsignal(signal.SIGTERM)
    yield
    signal.signal(signal.SIGINT, old[0])
    signal.signal(signal.SIGTERM, old[1])


def test_one_pass_of_the_worker_loop_writes_a_short_lived_heartbeat(
    api: TestClient, clear_heartbeat: None, keep_signal_handlers: None
) -> None:
    redis_client = get_redis()
    assert redis_client.exists(runner.HEARTBEAT_KEY) == 0
    # fetch() is where the loop waits for work; ending it with KeyboardInterrupt stops after one pass.
    with (
        patch("app.workers.queue.fetch", side_effect=KeyboardInterrupt),
        pytest.raises(KeyboardInterrupt),
    ):
        runner.run_forever()
    assert redis_client.exists(runner.HEARTBEAT_KEY) == 1
    ttl = redis_client.ttl(runner.HEARTBEAT_KEY)
    assert 0 < ttl <= runner.HEARTBEAT_TTL_SECONDS

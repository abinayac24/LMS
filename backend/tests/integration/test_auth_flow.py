import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from app.db.tenant_context import bind_tenant
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import DEMO_PASSWORD, TenantData, access_token, login, running_app

pytestmark = pytest.mark.integration

XHR = {"X-Requested-With": "XMLHttpRequest"}


async def _audit_actions(
    owner_sessions: async_sessionmaker[AsyncSession], tenant: TenantData
) -> list[str]:
    async with owner_sessions() as o:
        await bind_tenant(o, tenant.id)
        rows = (await o.execute(text("SELECT action FROM audit_events ORDER BY occurred_at"))).all()
    return [r.action for r in rows]


async def test_login_success_sets_hardened_cookie_and_profile(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    r = await login(api, t, "admin")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["tokenType"] == "Bearer" and data["expiresIn"] == 15 * 60
    assert data["user"]["email"] == t.email("admin")
    assert data["roles"][0]["key"] == "institution_admin"
    assert "people.user.manage" in data["permissions"]
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/api/v1/auth" in cookie
    assert "auth.login.success" in await _audit_actions(owner_sessions, t)


async def test_refresh_token_is_stored_hashed(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    r = await login(api, t, "student")
    plain = r.cookies.get("lms_refresh")
    assert plain
    async with owner_sessions() as o:
        await bind_tenant(o, t.id)
        hashes = [
            x[0] for x in (await o.execute(text("SELECT refresh_token_hash FROM sessions"))).all()
        ]
    assert hashes and plain not in hashes and all(len(h) == 64 for h in hashes)


async def test_wrong_password_and_unknown_user_are_indistinguishable(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    bad = await login(api, t, "admin", password="wrong-password")
    ghost = await api.post(
        "/api/v1/auth/login",
        headers=t.headers,
        json={"email": "ghost@nowhere.test", "password": "wrong-password"},
    )
    assert bad.status_code == ghost.status_code == 401
    strip = lambda r: {k: v for k, v in r.json()["error"].items() if k != "correlationId"}  # noqa: E731
    assert strip(bad) == strip(ghost)
    assert strip(bad)["code"] == "INVALID_CREDENTIALS"
    actions = await _audit_actions(owner_sessions, t)
    assert actions.count("auth.login.failed") == 2


async def test_account_lockout_after_repeated_failures(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    for _ in range(5):
        assert (await login(api, t, "faculty", password="bad")).status_code == 401
    # Correct password is now refused too (account locked) - same generic error.
    locked = await login(api, t, "faculty")
    assert locked.status_code == 401 and locked.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert "auth.account.locked" in await _audit_actions(owner_sessions, t)

    async with owner_sessions() as o:  # lock expires -> login works again
        await bind_tenant(o, t.id)
        await o.execute(
            text("UPDATE user_credentials SET locked_until = now() - interval '1 minute'")
        )
        await o.commit()
    assert (await login(api, t, "faculty")).status_code == 200


async def test_user_cannot_log_in_to_a_tenant_they_do_not_belong_to(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    r = await api.post(
        "/api/v1/auth/login",
        headers=b.headers,
        json={"email": a.email("admin"), "password": DEMO_PASSWORD},
    )
    assert r.status_code == 401 and r.json()["error"]["code"] == "INVALID_CREDENTIALS"


async def test_token_from_one_tenant_is_rejected_by_another(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    token = await access_token(api, a, "admin")
    ok = await api.get("/api/v1/auth/me", headers={**a.headers, "Authorization": f"Bearer {token}"})
    assert ok.status_code == 200
    cross = await api.get(
        "/api/v1/auth/me", headers={**b.headers, "Authorization": f"Bearer {token}"}
    )
    assert cross.status_code == 403 and cross.json()["error"]["code"] == "TENANT_MISMATCH"


async def test_tenant_resolution_by_domain_and_subdomain(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    by_domain = await api.get("/api/v1/auth/tenant-info", headers={"Host": t.domain})
    assert by_domain.status_code == 200 and by_domain.json()["data"]["slug"] == t.slug
    by_sub = await api.get(
        "/api/v1/auth/tenant-info", headers={"Host": f"{t.slug}.lms.localhost:5173"}
    )
    assert by_sub.status_code == 200 and by_sub.json()["data"]["slug"] == t.slug
    assert "id" not in by_sub.json()["data"]  # tenant id is never exposed pre-login
    unknown = await api.get("/api/v1/auth/tenant-info", headers={"Host": "nobody.example.test"})
    assert unknown.status_code == 404


async def test_host_wins_over_dev_header_and_header_is_off_when_disabled(
    make_tenant: Callable[..., Any],
) -> None:
    t: TenantData = await make_tenant()
    other: TenantData = await make_tenant()
    async with running_app() as (_, client):
        r = await client.get(
            "/api/v1/auth/tenant-info", headers={"Host": t.domain, "X-Tenant-Slug": other.slug}
        )
        assert r.json()["data"]["slug"] == t.slug
    async with running_app(dev_tenant_header_enabled=False) as (_, client):
        r = await client.get("/api/v1/auth/tenant-info", headers=t.headers)
        assert r.status_code == 404


async def test_inactive_tenant_is_blocked(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant(status="suspended")
    r = await login(api, t, "admin")
    assert r.status_code == 403 and r.json()["error"]["code"] == "TENANT_INACTIVE"


async def test_suspended_member_is_blocked_immediately(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    token = await access_token(api, t, "student")
    auth = {**t.headers, "Authorization": f"Bearer {token}"}
    assert (await api.get("/api/v1/auth/me", headers=auth)).status_code == 200
    async with owner_sessions() as o:
        await bind_tenant(o, t.id)
        await o.execute(text("UPDATE tenant_memberships SET status = 'suspended'"))
        await o.commit()
    r = await api.get("/api/v1/auth/me", headers=auth)
    assert r.status_code == 403 and r.json()["error"]["code"] == "ACCOUNT_INACTIVE"
    assert (await login(api, t, "student")).status_code == 401


async def test_invalid_tokens_are_rejected(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    good = await access_token(api, t, "admin")
    claims = jwt.decode(good, options={"verify_signature": False})

    def forge(secret: str = "x" * 40, alg: str = "HS256", **over: Any) -> str:
        return jwt.encode({**claims, **over}, secret, algorithm=alg)

    import os

    real_secret = os.environ["JWT_ACCESS_SECRET"]
    tokens = {
        "wrong-secret": forge(),
        "expired": forge(real_secret, exp=int(time.time()) - 60),
        "wrong-audience": forge(real_secret, aud="someone-else"),
        "wrong-issuer": forge(real_secret, iss="evil"),
        "garbage": "not.a.jwt",
        "tampered": good[:-4] + ("AAAA" if not good.endswith("AAAA") else "BBBB"),
    }
    for name, token in tokens.items():
        r = await api.get(
            "/api/v1/auth/me", headers={**t.headers, "Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 401, name
        assert r.json()["error"]["code"] == "INVALID_TOKEN", name


async def test_refresh_requires_csrf_header_and_cookie(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    await login(api, t, "admin")
    no_header = await api.post("/api/v1/auth/refresh", headers=t.headers)
    assert (
        no_header.status_code == 403 and no_header.json()["error"]["code"] == "CSRF_HEADER_REQUIRED"
    )
    api.cookies.clear()
    no_cookie = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
    assert no_cookie.status_code == 401


async def test_refresh_rotation_issues_new_working_tokens(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    first = await login(api, t, "admin")
    old_cookie = first.cookies.get("lms_refresh")
    r = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
    assert r.status_code == 200
    new_cookie = r.cookies.get("lms_refresh")
    assert new_cookie and new_cookie != old_cookie
    new_access = r.json()["data"]["accessToken"]
    me = await api.get(
        "/api/v1/auth/me", headers={**t.headers, "Authorization": f"Bearer {new_access}"}
    )
    assert me.status_code == 200
    # Rotation alone does not break in-flight requests: the previous access token lives on
    # until it expires (logout / reuse detection revoke the family and end it immediately).
    old_access = first.json()["data"]["accessToken"]
    in_flight = await api.get(
        "/api/v1/auth/me", headers={**t.headers, "Authorization": f"Bearer {old_access}"}
    )
    assert in_flight.status_code == 200


async def test_refresh_token_reuse_revokes_the_whole_family(
    make_tenant: Callable[..., Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    async with running_app(refresh_reuse_grace_seconds=0) as (_, api):
        first = await login(api, t, "admin")
        stolen = first.cookies.get("lms_refresh")
        legit = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
        assert legit.status_code == 200
        legit_access = legit.json()["data"]["accessToken"]

        # attacker replays the already-rotated token
        api.cookies.clear()
        api.cookies.set("lms_refresh", stolen, path="/api/v1/auth")
        replay = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
        assert replay.status_code == 401

        # the legitimate session (same family) is dead too, both refresh and access token
        api.cookies.clear()
        api.cookies.set("lms_refresh", legit.cookies.get("lms_refresh"), path="/api/v1/auth")
        again = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
        assert again.status_code == 401
        me = await api.get(
            "/api/v1/auth/me", headers={**t.headers, "Authorization": f"Bearer {legit_access}"}
        )
        assert me.status_code == 401 and me.json()["error"]["code"] == "SESSION_REVOKED"
    assert "auth.refresh.reuse_detected" in await _audit_actions(owner_sessions, t)


async def test_parallel_refresh_within_grace_does_not_kill_the_session(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    first = await login(api, t, "admin")
    stale = first.cookies.get("lms_refresh")
    ok = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
    assert ok.status_code == 200
    good_cookie = ok.cookies.get("lms_refresh")

    api.cookies.clear()
    api.cookies.set("lms_refresh", stale, path="/api/v1/auth")
    raced = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
    assert raced.status_code == 401 and raced.json()["error"]["code"] == "REFRESH_CONFLICT"

    api.cookies.clear()
    api.cookies.set("lms_refresh", good_cookie, path="/api/v1/auth")
    still = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
    assert still.status_code == 200


async def test_logout_revokes_session_and_clears_cookie(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    r = await login(api, t, "admin")
    access = r.json()["data"]["accessToken"]
    auth = {**t.headers, "Authorization": f"Bearer {access}"}

    no_header = await api.post("/api/v1/auth/logout", headers=t.headers)
    assert no_header.status_code == 403

    out = await api.post("/api/v1/auth/logout", headers={**t.headers, **XHR})
    assert out.status_code == 204
    assert (
        "lms_refresh=" in out.headers["set-cookie"]
        and "max-age=0" in out.headers["set-cookie"].lower()
    )

    assert (await api.get("/api/v1/auth/me", headers=auth)).status_code == 401
    assert (await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})).status_code == 401
    assert "auth.logout" in await _audit_actions(owner_sessions, t)


async def test_expired_refresh_token_is_rejected(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    await login(api, t, "admin")
    async with owner_sessions() as o:
        await bind_tenant(o, t.id)
        await o.execute(
            text("UPDATE sessions SET expires_at = :e"),
            {"e": datetime.now(UTC) - timedelta(seconds=1)},
        )
        await o.commit()
    r = await api.post("/api/v1/auth/refresh", headers={**t.headers, **XHR})
    assert r.status_code == 401


async def test_login_body_rejects_client_supplied_tenant(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    r = await api.post(
        "/api/v1/auth/login",
        headers=a.headers,
        json={"email": a.email("admin"), "password": DEMO_PASSWORD, "tenantId": str(b.id)},
    )
    assert r.status_code == 400 and r.json()["error"]["details"][0]["type"] == "extra_forbidden"


async def test_health_still_works_and_is_public(api: AsyncClient) -> None:
    assert (await api.get("/api/v1/health")).status_code == 200
    ready = await api.get("/api/v1/health/ready")
    assert ready.status_code == 200 and ready.json()["data"]["checks"] == {
        "postgres": "ok",
        "redis": "ok",
    }

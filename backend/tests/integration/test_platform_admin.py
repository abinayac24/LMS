"""Sprint 6: Platform Admin, institution provisioning, invitations, tenant status, platform audit."""

import asyncio
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from app.authz.system_roles import CORE_ROLE_KEYS
from app.db.tenant_context import bind_platform, bind_tenant
from app.modules.auth.passwords import hash_password
from app.modules.platform import service as platform_service
from app.modules.platform.models import PlatformAdmin
from httpx import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token
from tests.integration.test_institution_people import PASSWORD, Client, admin_of

pytestmark = pytest.mark.integration

PLATFORM_PASSWORD = "Platf0rm!Secret99"


@dataclass
class PlatformClient:
    api: AsyncClient
    token: str
    email: str

    async def call(self, method: str, path: str, json: Any = None, params: Any = None) -> Response:
        return await self.api.request(
            method,
            f"/api/v1/platform{path}",
            json=json,
            params=params,
            headers={"Authorization": f"Bearer {self.token}"},
        )

    async def ok(self, method: str, path: str, json: Any = None, status: int = 200) -> Any:
        r = await self.call(method, path, json)
        assert r.status_code == status, f"{method} {path} -> {r.status_code} {r.text}"
        return r.json()["data"]


async def new_platform_admin(
    owner_sessions: async_sessionmaker[AsyncSession], email: str | None = None
) -> str:
    email = email or f"root-{uuid.uuid4().hex[:8]}@platform.test"
    async with owner_sessions() as session:
        await bind_platform(session)
        session.add(
            PlatformAdmin(
                email=email,
                full_name="Platform Root",
                password_hash=await hash_password(PLATFORM_PASSWORD),
            )
        )
        await session.commit()
    return email


async def platform_login(
    api: AsyncClient, email: str, password: str = PLATFORM_PASSWORD
) -> Response:
    return await api.post(
        "/api/v1/platform/auth/login", json={"email": email, "password": password}
    )


@pytest.fixture
async def platform(
    api: AsyncClient, owner_sessions: async_sessionmaker[AsyncSession]
) -> PlatformClient:
    email = await new_platform_admin(owner_sessions)
    r = await platform_login(api, email)
    assert r.status_code == 200, r.text
    return PlatformClient(api, r.json()["data"]["accessToken"], email)


@pytest.fixture
def mails(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Captures outgoing invitation emails instead of sending them."""
    sent: list[Any] = []

    async def fake(_config: Any, items: list[Any], **_kw: Any) -> list[str | None]:
        sent.extend(items)
        return [None] * len(items)

    monkeypatch.setattr(platform_service, "send_emails_detailed", fake)
    return sent


def institution_body(**overrides: Any) -> dict[str, Any]:
    code = "T" + uuid.uuid4().hex[:8].upper()
    body: dict[str, Any] = {
        "name": f"College {code}",
        "code": code,
        "institutionType": "college",
        "contactEmail": f"office@{code.lower()}.test",
        "contactPhone": "+91 100 200 3000",
        "address": "1 Main Road, Chennai",
        "adminName": "Gina Admin",
        "adminEmail": f"gina@{code.lower()}.test",
    }
    body.update(overrides)
    return body


def token_from(mail: Any) -> str:
    match = re.search(r"token=([A-Za-z0-9_-]+)", mail.text)
    assert match, mail.text
    return match.group(1)


# ---------------------------------------------------------------- authentication
async def test_platform_identity_is_separate_from_tenant_roles(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    platform: PlatformClient,
) -> None:
    t: TenantData = await make_tenant()
    tenant_admin_token = await access_token(api, t, "admin")

    # no token / a tenant Institution Admin token: not a platform admin
    assert (await api.get("/api/v1/platform/dashboard")).status_code == 401
    forged = await api.get(
        "/api/v1/platform/dashboard", headers={"Authorization": f"Bearer {tenant_admin_token}"}
    )
    assert forged.status_code == 401
    # ...and a platform token is not a tenant session either
    cross = await api.get(
        "/api/v1/campuses",
        headers={**t.headers, "Authorization": f"Bearer {platform.token}"},
    )
    assert cross.status_code == 401
    # a platform admin who is not a tenant member cannot sign in to an institution
    tenant_login = await api.post(
        "/api/v1/auth/login",
        headers=t.headers,
        json={"email": platform.email, "password": PLATFORM_PASSWORD},
    )
    assert tenant_login.status_code == 401
    # and a tenant administrator cannot sign in to the platform
    assert (await platform_login(api, t.email("admin"), PASSWORD)).status_code == 401

    me = await platform.ok("GET", "/auth/me")
    assert me["email"] == platform.email


async def test_platform_login_failures_and_lockout(
    api: AsyncClient, owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    email = await new_platform_admin(owner_sessions)
    assert (await platform_login(api, "nobody@platform.test")).status_code == 401
    for _ in range(5):
        assert (await platform_login(api, email, "wrong-Passw0rd!x")).status_code == 401
    locked = await platform_login(api, email)  # correct password, but locked
    assert locked.status_code == 401
    assert locked.json()["error"]["code"] == "INVALID_CREDENTIALS"


async def test_disabled_platform_admin_loses_access_immediately(
    api: AsyncClient,
    platform: PlatformClient,
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    assert (await platform.call("GET", "/dashboard")).status_code == 200
    async with owner_sessions() as session:
        await bind_platform(session)
        await session.execute(
            text("UPDATE platform_admins SET status = 'disabled' WHERE email = :e"),
            {"e": platform.email},
        )
        await session.commit()
    assert (await platform.call("GET", "/dashboard")).status_code == 403


# ------------------------------------------------------------------ provisioning
async def test_provisioning_creates_a_complete_institution_and_invites_its_admin(
    api: AsyncClient,
    platform: PlatformClient,
    mails: list[Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    body = institution_body()
    created = await platform.ok("POST", "/institutions", body, status=201)
    assert created["invitationEmailSent"] is True
    inst = created["institution"]
    slug, tenant_id = body["code"].lower(), inst["id"]
    assert inst["status"] == "active" and inst["slug"] == slug
    assert inst["institutionCode"] == body["code"].upper()
    assert inst["contactEmail"] == body["contactEmail"] and inst["address"] == body["address"]
    assert inst["admins"][0]["email"] == body["adminEmail"]
    assert inst["admins"][0]["state"] == "invited"

    # nothing secret in the API response; exactly one mail, carrying a link and no password
    assert "token" not in str(created).lower() and "password" not in str(created).lower()
    assert len(mails) == 1 and mails[0].to == body["adminEmail"]
    assert (
        "accept-invitation?tenant=" in mails[0].text
        and "#token=" in mails[0].text
        and "temporary password" not in mails[0].text.lower()
    )
    token = token_from(mails[0])

    # tenant-owned rows exist under the NEW tenant id only (system roles, institution, membership)
    async with owner_sessions() as session:
        await bind_tenant(session, uuid.UUID(tenant_id))
        # a new institution starts with ONLY the core technical roles; the other predefined roles
        # are created lazily when a feature needs them (CORE_ROLE_KEYS)
        role_keys = set((await session.execute(text("SELECT key FROM roles"))).scalars())
        assert role_keys == set(CORE_ROLE_KEYS)
        wrong = (
            await session.execute(
                text("SELECT count(*) FROM roles WHERE tenant_id <> :t"), {"t": tenant_id}
            )
        ).scalar_one()
        assert wrong == 0
        stored = (
            (await session.execute(text("SELECT token_hash FROM user_invitations"))).scalars().all()
        )
        assert stored and token not in stored[0]  # only a hash is stored
    async with app_sessions() as session:  # the runtime role cannot see it without a context
        assert (await session.execute(text("SELECT count(*) FROM roles"))).scalar_one() == 0

    # nobody can sign in before the invitation is accepted (random, undisclosed password)
    headers = {"X-Tenant-Slug": slug}
    pre = await api.post(
        "/api/v1/auth/login",
        headers=headers,
        json={"email": body["adminEmail"], "password": PASSWORD},
    )
    assert pre.status_code == 401

    # accepting: weak password refused, then success, then the link is dead
    weak = await api.post(
        "/api/v1/auth/accept-invitation",
        headers=headers,
        json={"token": token, "password": "short"},
    )
    assert weak.status_code == 400
    accepted = await api.post(
        "/api/v1/auth/accept-invitation",
        headers=headers,
        json={"token": token, "password": PASSWORD},
    )
    assert accepted.status_code == 204, accepted.text
    again = await api.post(
        "/api/v1/auth/accept-invitation",
        headers=headers,
        json={"token": token, "password": PASSWORD + "x"},
    )
    assert again.status_code == 422 and again.json()["error"]["code"] == "INVITATION_USED"

    login = await api.post(
        "/api/v1/auth/login",
        headers=headers,
        json={"email": body["adminEmail"], "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    data = login.json()["data"]
    assert data["mustChangePassword"] is False
    assert data["roles"][0]["key"] == "institution_admin"
    admin = Client(
        api, TenantData(uuid.UUID(tenant_id), slug, "", uuid.uuid4()), data["accessToken"]
    )
    assert (await admin.get("/institution/profile")).status_code == 200  # their own institution
    detail = await platform.ok("GET", f"/institutions/{tenant_id}")
    assert detail["admins"][0]["state"] == "active" and detail["memberCount"] == 1

    # the invitation of one institution is useless at another institution's host
    other = institution_body()
    other_created = await platform.ok("POST", "/institutions", other, status=201)
    cross = await api.post(
        "/api/v1/auth/accept-invitation",
        headers={"X-Tenant-Slug": slug},  # the FIRST institution's host
        json={"token": token_from(mails[-1]), "password": PASSWORD},
    )
    assert cross.status_code == 422
    assert other_created["institution"]["admins"][0]["state"] == "invited"


async def test_duplicates_and_partial_failures_leave_nothing_behind(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    platform: PlatformClient,
    mails: list[Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    existing: TenantData = await make_tenant()
    body = institution_body()
    await platform.ok("POST", "/institutions", body, status=201)

    again = await platform.call("POST", "/institutions", body)
    assert again.status_code == 409 and again.json()["error"]["code"] == "DUPLICATE"

    # the administrator's email is already registered (in another institution): refused, and the
    # new institution is rolled back completely
    clash = institution_body(adminEmail=existing.email("admin"))
    refused = await platform.call("POST", "/institutions", clash)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "ADMIN_EMAIL_IN_USE"
    assert existing.email("admin") not in refused.text.replace(
        refused.json()["error"]["message"], ""
    )
    async with owner_sessions() as session:
        left = (
            await session.execute(
                text("SELECT count(*) FROM tenants WHERE slug = :s"), {"s": clash["code"].lower()}
            )
        ).scalar_one()
        assert left == 0
    assert len(mails) == 1  # no invitation for the failed attempts

    # validation
    bad = await platform.call("POST", "/institutions", institution_body(code="x y"))
    assert bad.status_code == 400
    bad = await platform.call("POST", "/institutions", {**institution_body(), "tenantId": "x"})
    assert bad.status_code == 400  # unknown fields (e.g. a client-chosen tenant id) are rejected


async def test_concurrent_duplicate_submissions_create_one_institution(
    platform: PlatformClient, mails: list[Any], owner_sessions: async_sessionmaker[AsyncSession]
) -> None:
    body = institution_body()
    results = await asyncio.gather(
        *[platform.call("POST", "/institutions", body) for _ in range(3)]
    )
    assert sorted(r.status_code for r in results) == [201, 409, 409]
    async with owner_sessions() as session:
        count = (
            await session.execute(
                text("SELECT count(*) FROM tenants WHERE slug = :s"), {"s": body["code"].lower()}
            )
        ).scalar_one()
        assert count == 1
    assert len(mails) == 1


async def test_resend_invitation_invalidates_the_previous_link(
    api: AsyncClient, platform: PlatformClient, mails: list[Any]
) -> None:
    body = institution_body()
    inst = (await platform.ok("POST", "/institutions", body, status=201))["institution"]
    first = token_from(mails[0])
    user_id = inst["admins"][0]["userId"]
    resent = await platform.ok("POST", f"/institutions/{inst['id']}/admins/{user_id}/invitation")
    assert resent["invitationEmailSent"] is True and len(mails) == 2
    headers = {"X-Tenant-Slug": body["code"].lower()}
    old = await api.post(
        "/api/v1/auth/accept-invitation",
        headers=headers,
        json={"token": first, "password": PASSWORD},
    )
    assert old.status_code == 422  # superseded
    fresh = await api.post(
        "/api/v1/auth/accept-invitation",
        headers=headers,
        json={"token": token_from(mails[1]), "password": PASSWORD},
    )
    assert fresh.status_code == 204
    # an activated administrator needs no new invitation
    done = await platform.call("POST", f"/institutions/{inst['id']}/admins/{user_id}/invitation")
    assert done.status_code == 422 and done.json()["error"]["code"] == "ALREADY_ACTIVATED"


# ------------------------------------------------------------ management and status
async def test_list_filter_edit_and_dashboard_use_real_data(
    platform: PlatformClient,
    make_tenant: Callable[..., Any],
    mails: list[Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    await make_tenant()
    before = await platform.ok("GET", "/dashboard")
    body = institution_body()
    created = (await platform.ok("POST", "/institutions", body, status=201))["institution"]
    after = await platform.ok("GET", "/dashboard")
    assert after["totalInstitutions"] == before["totalInstitutions"] + 1
    assert after["activeInstitutions"] == before["activeInstitutions"] + 1
    assert after["totalUsers"] == before["totalUsers"] + 1
    assert after["recentInstitutions"][0]["id"] == created["id"]
    async with owner_sessions() as session:
        real = (await session.execute(text("SELECT count(*) FROM tenants"))).scalar_one()
    assert after["totalInstitutions"] == real

    found = (await platform.call("GET", "/institutions", params={"q": body["code"]})).json()
    assert found["meta"]["total"] == 1 and found["data"][0]["slug"] == body["code"].lower()

    edited = await platform.ok(
        "PATCH",
        f"/institutions/{created['id']}",
        {"name": "Renamed College", "contactPhone": "+91 999", "institutionType": "institute"},
    )
    assert edited["name"] == "Renamed College" and edited["contactPhone"] == "+91 999"
    assert edited["institutionType"] == "institute"
    assert (
        await platform.call("PATCH", f"/institutions/{created['id']}", {"code": "NEW"})
    ).status_code == 400

    # deactivate: status flips, the list filters it, the dashboard counts it
    off = await platform.ok("POST", f"/institutions/{created['id']}/deactivate")
    assert off["status"] == "suspended"
    inactive = (await platform.call("GET", "/institutions", params={"status": "inactive"})).json()
    assert created["id"] in {i["id"] for i in inactive["data"]}
    assert (await platform.ok("GET", "/dashboard"))["inactiveInstitutions"] == before[
        "inactiveInstitutions"
    ] + 1

    audit = (await platform.call("GET", "/audit", params={"tenantId": created["id"]})).json()
    actions = [e["action"] for e in audit["data"]]
    for expected in (
        "institution.created",
        "institution_admin.created",
        "onboarding.invitation_created",
        "onboarding.invitation_sent",
        "institution.updated",
        "institution.deactivated",
    ):
        assert expected in actions, actions
    updated = next(e for e in audit["data"] if e["action"] == "institution.updated")
    assert updated["metadata"]["after"]["name"] == "Renamed College"
    assert updated["actorName"] == "Platform Root" and updated["tenantName"] == "Renamed College"
    # nothing sensitive is ever written to the audit trail
    blob = str(audit)
    assert token_from(mails[0]) not in blob and "password" not in blob.lower().replace(
        "password_generated", ""
    )


async def test_deactivated_institution_is_locked_out_but_keeps_its_data(
    api: AsyncClient, make_tenant: Callable[..., Any], platform: PlatformClient
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    await admin.ok("POST", "/campuses", {"code": "KEEP", "name": "Kept Campus"}, status=201)

    await platform.ok("POST", f"/institutions/{t.id}/deactivate")
    blocked = await admin.call("GET", "/campuses")  # an existing session stops at once
    assert blocked.status_code == 403 and blocked.json()["error"]["code"] == "TENANT_INACTIVE"
    login = await api.post(
        "/api/v1/auth/login",
        headers=t.headers,
        json={"email": t.email("admin"), "password": PASSWORD},
    )
    assert login.status_code in (401, 403) or login.json()["error"]["code"] == "TENANT_INACTIVE"
    assert login.status_code != 200
    # other institutions are unaffected
    other: TenantData = await make_tenant()
    assert (await (await admin_of(api, other)).call("GET", "/campuses")).status_code == 200

    await platform.ok("POST", f"/institutions/{t.id}/activate")
    back = await admin.get("/campuses")
    assert back.status_code == 200 and back.json()["meta"]["total"] == 1  # data preserved
    # repeating a transition is harmless
    assert (await platform.ok("POST", f"/institutions/{t.id}/activate"))["status"] == "active"


# ------------------------------------------------------------------- audit separation
async def test_platform_and_tenant_audit_trails_are_separate(
    api: AsyncClient,
    platform: PlatformClient,
    mails: list[Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    body = institution_body()
    inst = (await platform.ok("POST", "/institutions", body, status=201))["institution"]
    headers = {"X-Tenant-Slug": body["code"].lower()}
    await api.post(
        "/api/v1/auth/accept-invitation",
        headers=headers,
        json={"token": token_from(mails[0]), "password": PASSWORD},
    )
    login = await api.post(
        "/api/v1/auth/login",
        headers=headers,
        json={"email": body["adminEmail"], "password": PASSWORD},
    )
    token = login.json()["data"]["accessToken"]
    tenant_audit = await api.get(
        "/api/v1/institution/audit",
        headers={**headers, "Authorization": f"Bearer {token}"},
        params={"pageSize": 100},
    )
    actions = {e["action"] for e in tenant_audit.json()["data"]}
    assert not any(
        a.startswith(("institution.created", "onboarding.", "platform.")) for a in actions
    )
    assert "auth.invitation_accepted" in actions or "auth.login.success" in actions

    async with owner_sessions() as session:
        await bind_platform(session)
        names = (
            (await session.execute(text("SELECT action FROM platform_audit_events")))
            .scalars()
            .all()
        )
    assert "auth.login.success" not in names and "institution.created" in names
    assert inst["id"]


# ------------------------------------------------------------------- database level
async def test_platform_tables_and_functions_are_gated_in_sql(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    platform: PlatformClient,
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    async with app_sessions() as session:
        # a tenant-bound runtime session sees no platform rows...
        await bind_tenant(session, t.id)
        for table in ("platform_admins", "platform_audit_events"):
            count = (await session.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one()  # noqa: S608
            assert count == 0, table
        # ...cannot create or suspend tenants...
        with pytest.raises(Exception, match="platform context required"):
            await session.execute(
                text("SELECT platform_create_tenant('x', 'sneaky', 'college', 'UTC')")
            )
        await session.rollback()
        await bind_tenant(session, t.id)
        with pytest.raises(Exception, match="platform context required"):
            await session.execute(
                text("SELECT platform_set_tenant_status(:i, 'suspended')"), {"i": t.id}
            )
        await session.rollback()
        # ...and has no direct write access to the tenants table at all
        await bind_tenant(session, t.id)
        with pytest.raises(Exception, match="permission denied"):
            await session.execute(text("UPDATE tenants SET status = 'suspended'"))
        await session.rollback()
        with pytest.raises(Exception, match="permission denied|row-level security"):
            await session.execute(text("INSERT INTO tenants (name, slug) VALUES ('x', 'sneaky2')"))
        await session.rollback()

    # a platform session has NO tenant data until a tenant is named explicitly
    async with app_sessions() as session:
        await bind_platform(session)
        assert (await session.execute(text("SELECT count(*) FROM campuses"))).scalar_one() == 0
        assert (await session.execute(text("SELECT count(*) FROM roles"))).scalar_one() == 0
        assert (
            await session.execute(text("SELECT count(*) FROM platform_admins"))
        ).scalar_one() >= 1
        assert (await session.execute(text("SELECT count(*) FROM tenants"))).scalar_one() >= 1


def test_every_platform_route_is_platform_or_public() -> None:
    from app.core.config import Settings
    from app.main import create_app
    from fastapi.dependencies.utils import get_dependant

    from tests.test_security_units import _iter_operations, _markers_in

    app = create_app(
        Settings(  # type: ignore[call-arg]
            env="test",
            database_url="postgresql+asyncpg://u:p@h/db",
            redis_url="redis://h/0",
            jwt_access_secret="a" * 40,
            jwt_refresh_secret="b" * 40,
        )
    )
    seen = 0
    for path, route, inherited in _iter_operations(list(app.router.routes)):
        if not path.startswith("/api/v1/platform"):
            continue
        markers = _markers_in(route.dependant)
        for dep in inherited:
            markers.extend(_markers_in(get_dependant(path=path, call=dep.dependency)))
        seen += 1
        expected = "public" if path == "/api/v1/platform/auth/login" else "platform"
        assert markers == [expected], (path, markers)
    assert seen >= 9

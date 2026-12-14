"""The Super Admin console link (/api/v1/internal/console) and the campus limit it sets.

End to end: the console creates an organization -> the invited administrator accepts on the
institution app -> campuses stop at the limit -> the console raises it, suspends and re-activates.
"""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import running_app

KEY = "console-link-key-" + "k" * 24
PASSWORD = "Console-Link-Pass-9!"
BASE = "/api/v1/internal/console"


@pytest.fixture
async def console() -> AsyncIterator[AsyncClient]:
    async with running_app(platform_service_key=KEY) as (_app, client):
        client.headers["Authorization"] = f"Bearer {KEY}"
        yield client


def body(code: str | None = None, *, limit: int = 2, **extra: Any) -> dict[str, Any]:
    code = code or f"ORG{uuid.uuid4().hex[:8].upper()}"
    return {
        "name": f"Org {code}",
        "code": code,
        "type": "college",
        "timezone": "UTC",
        "max_campuses": limit,
        "admin_email": f"admin-{code.lower()}@example.test",
        "admin_full_name": "First Admin",
        "city": "Pune",
        **extra,
    }


async def create(console: AsyncClient, **kwargs: Any) -> dict[str, Any]:
    response = await console.post(f"{BASE}/organizations", json=body(**kwargs))
    assert response.status_code == 201, response.text
    return response.json()


async def accept(client: AsyncClient, slug: str, token: str) -> None:
    response = await client.post(
        "/api/v1/auth/accept-invitation",
        headers={"X-Tenant-Slug": slug},
        json={"token": token, "password": PASSWORD},
    )
    assert response.status_code == 204, response.text


async def admin_token(client: AsyncClient, slug: str, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        headers={"X-Tenant-Slug": slug},
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return str(response.json()["data"]["accessToken"])


async def add_campus(client: AsyncClient, slug: str, token: str, code: str) -> Any:
    return await client.post(
        "/api/v1/campuses",
        headers={"X-Tenant-Slug": slug, "Authorization": f"Bearer {token}"},
        json={"code": code, "name": f"Campus {code}"},
    )


# --------------------------------------------------------------------------- the link itself
async def test_link_is_closed_without_the_key() -> None:
    async with running_app(platform_service_key=None) as (_app, client):  # unset: fails closed
        refused = await client.get(f"{BASE}/stats", headers={"Authorization": f"Bearer {KEY}"})
        assert refused.status_code == 503
    async with running_app(platform_service_key=KEY) as (_app, client):
        assert (await client.get(f"{BASE}/stats")).status_code == 401
        wrong = await client.get(f"{BASE}/stats", headers={"Authorization": "Bearer nope"})
        assert wrong.status_code == 401
        assert (
            await client.get(f"{BASE}/stats", headers={"Authorization": f"Bearer {KEY}"})
        ).status_code == 200


# ------------------------------------------------------------ create -> accept -> campus limit
async def test_create_accept_and_campus_limit(console: AsyncClient) -> None:
    created = await create(console, limit=2)
    org, invitation = created["organization"], created["invitation"]
    slug = org["slug"]
    assert org["status"] == "active" and org["max_campuses"] == 2 and org["campus_count"] == 0
    assert org["profile"]["city"] == "Pune"
    assert [a["state"] for a in org["admins"]] == ["invited"]
    assert invitation["email"] == org["admins"][0]["email"] and len(invitation["token"]) > 20

    await accept(console, slug, invitation["token"])
    token = await admin_token(console, slug, invitation["email"])

    assert (await add_campus(console, slug, token, "C1")).status_code == 201
    assert (await add_campus(console, slug, token, "C2")).status_code == 201
    third = await add_campus(console, slug, token, "C3")
    assert third.status_code == 409, third.text
    assert third.json()["error"]["code"] == "CAMPUS_LIMIT_REACHED"

    # below current usage is refused; at usage it is fine; raising it lets the third campus in
    below = await console.put(f"{BASE}/organizations/{org['id']}/limits", json={"max_campuses": 1})
    assert below.status_code == 422 and below.json()["error"]["code"] == "LIMIT_BELOW_USAGE"
    raised = await console.put(f"{BASE}/organizations/{org['id']}/limits", json={"max_campuses": 3})
    assert raised.status_code == 200 and raised.json()["max_campuses"] == 3
    assert (await add_campus(console, slug, token, "C3")).status_code == 201
    assert (await console.get(f"{BASE}/organizations/{org['id']}")).json()["campus_count"] == 3


async def test_the_institution_admin_cannot_change_the_limit(console: AsyncClient) -> None:
    created = await create(console, limit=1)
    slug, invitation = created["organization"]["slug"], created["invitation"]
    await accept(console, slug, invitation["token"])
    token = await admin_token(console, slug, invitation["email"])
    # the limit is visible nowhere writable from a tenant session: the campus endpoint is the only door
    assert (await add_campus(console, slug, token, "ONE")).status_code == 201
    assert (await add_campus(console, slug, token, "TWO")).status_code == 409


# ----------------------------------------------------------------------- duplicates, rollback
async def test_duplicate_code_and_admin_email_leave_nothing_behind(console: AsyncClient) -> None:
    first = await create(console, code="DUPCODE1")
    again = await console.post(f"{BASE}/organizations", json=body("DUPCODE1"))
    assert again.status_code == 409 and again.json()["error"]["code"] == "DUPLICATE"

    taken = body("DUPCODE2", admin_email=first["invitation"]["email"])
    clash = await console.post(f"{BASE}/organizations", json=taken)
    assert clash.status_code == 409 and clash.json()["error"]["code"] == "ADMIN_EMAIL_IN_USE"
    # the failed attempt created no organization
    listing = await console.get(f"{BASE}/organizations", params={"q": "DUPCODE2"})
    assert listing.json()["total"] == 0

    bad = await console.post(f"{BASE}/organizations", json=body("BAD CODE!"))
    assert bad.status_code in (400, 422)


# -------------------------------------------------------------------- suspend / activate / edit
async def test_suspend_blocks_the_institution_and_activate_restores_it(
    console: AsyncClient,
) -> None:
    created = await create(console)
    org, invitation = created["organization"], created["invitation"]
    slug = org["slug"]
    await accept(console, slug, invitation["token"])
    token = await admin_token(console, slug, invitation["email"])

    suspended = await console.post(f"{BASE}/organizations/{org['id']}/suspend")
    assert suspended.status_code == 200 and suspended.json()["status"] == "suspended"
    refused = await console.get(
        "/api/v1/auth/me", headers={"X-Tenant-Slug": slug, "Authorization": f"Bearer {token}"}
    )
    assert refused.status_code in (401, 403)
    assert (
        await console.post(f"{BASE}/organizations/{org['id']}/suspend")
    ).status_code == 200  # idempotent

    active = await console.post(f"{BASE}/organizations/{org['id']}/activate")
    assert active.json()["status"] == "active"
    again = await console.get(
        "/api/v1/auth/me", headers={"X-Tenant-Slug": slug, "Authorization": f"Bearer {token}"}
    )
    assert again.status_code == 200


async def test_edit_changes_only_the_fields_sent(console: AsyncClient) -> None:
    created = await create(console, website_url="https://old.example.test")
    org = created["organization"]
    edited = await console.patch(
        f"{BASE}/organizations/{org['id']}", json={"name": "Renamed College", "city": "Mumbai"}
    )
    assert edited.status_code == 200, edited.text
    data = edited.json()
    assert data["name"] == "Renamed College" and data["display_name"] == "Renamed College"
    assert data["profile"]["city"] == "Mumbai"
    assert data["profile"]["website_url"] == "https://old.example.test"  # untouched


# ------------------------------------------------------------------------------- invitations
async def test_reissue_and_replace_the_first_administrator(console: AsyncClient) -> None:
    created = await create(console)
    org, first = created["organization"], created["invitation"]
    slug = org["slug"]

    again = await console.post(f"{BASE}/organizations/{org['id']}/admin-invitation", json={})
    assert again.status_code == 200 and again.json()["token"] != first["token"]
    old = await console.post(
        "/api/v1/auth/accept-invitation",
        headers={"X-Tenant-Slug": slug},
        json={"token": first["token"], "password": PASSWORD},
    )
    assert old.status_code >= 400  # the first link was replaced

    replaced = await console.post(
        f"{BASE}/organizations/{org['id']}/admin-invitation",
        json={
            "admin_email": f"new-{uuid.uuid4().hex[:6]}@example.test",
            "admin_full_name": "New Admin",
            "revoke_previous": True,
        },
    )
    assert replaced.status_code == 200, replaced.text
    states = {
        a["email"]: a["state"]
        for a in (await console.get(f"{BASE}/organizations/{org['id']}")).json()["admins"]
    }
    assert states[first["email"]] == "suspended"
    assert states[replaced.json()["email"]] == "invited"

    await accept(console, slug, replaced.json()["token"])
    done = await console.post(f"{BASE}/organizations/{org['id']}/admin-invitation", json={})
    assert done.status_code == 422 and done.json()["error"]["code"] == "ALREADY_ACTIVATED"


async def test_stats_and_listing(console: AsyncClient) -> None:
    created = await create(console)
    org = created["organization"]
    stats = (await console.get(f"{BASE}/stats")).json()
    assert stats["organizations_total"] >= 1 and stats["organizations_active"] >= 1
    listing = await console.get(
        f"{BASE}/organizations", params={"q": org["slug"], "status": "active"}
    )
    assert listing.json()["total"] == 1 and listing.json()["items"][0]["id"] == org["id"]


# --------------------------------------------------------------- admin-change (send / revoke)
CHANGE = "{base}/organizations/{org}/admin-change"


async def change(console: AsyncClient, org_id: str, **payload: Any) -> Any:
    return await console.post(CHANGE.format(base=BASE, org=org_id), json=payload)


async def accepted_org(console: AsyncClient) -> tuple[dict[str, Any], str, str]:
    created = await create(console)
    org, inv = created["organization"], created["invitation"]
    await accept(console, org["slug"], inv["token"])
    return org, inv["email"], await admin_token(console, org["slug"], inv["email"])


def new_email() -> str:
    return f"new-{uuid.uuid4().hex[:8]}@example.test"


async def can_use(console: AsyncClient, slug: str, token: str) -> bool:
    response = await console.get(
        "/api/v1/auth/me", headers={"X-Tenant-Slug": slug, "Authorization": f"Bearer {token}"}
    )
    return response.status_code == 200


async def test_new_email_alone_records_the_admin_and_invites_nobody(console: AsyncClient) -> None:
    org, _old, token = await accepted_org(console)
    r = await change(console, org["id"], admin_email=new_email(), admin_full_name="Second Admin")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["created"] and not out["invited"] and out["token"] is None and out["revoked"] == 0
    assert await can_use(console, org["slug"], token)  # the previous admin is untouched


async def test_send_invitation_is_the_only_thing_that_issues_a_token(console: AsyncClient) -> None:
    org, _old, _token = await accepted_org(console)
    r = await change(
        console,
        org["id"],
        admin_email=new_email(),
        admin_full_name="Second Admin",
        send_invitation=True,
    )
    assert r.status_code == 200, r.text
    assert r.json()["invited"] and len(r.json()["token"]) > 20


async def test_revoke_with_the_same_email_locks_that_admin_out(console: AsyncClient) -> None:
    org, email, token = await accepted_org(console)
    r = await change(console, org["id"], revoke_current=True)
    assert r.status_code == 200, r.text
    assert r.json()["revoked"] == 1 and not r.json()["invited"]
    assert not await can_use(console, org["slug"], token)  # the open session is dead
    login = await console.post(
        "/api/v1/auth/login",
        headers={"X-Tenant-Slug": org["slug"]},
        json={"email": email, "password": PASSWORD},
    )
    assert login.status_code >= 400


async def test_new_email_with_revoke_and_send_is_a_handover(console: AsyncClient) -> None:
    org, _old, token = await accepted_org(console)
    r = await change(
        console,
        org["id"],
        admin_email=new_email(),
        admin_full_name="Successor",
        send_invitation=True,
        revoke_current=True,
    )
    assert r.status_code == 200, r.text
    assert r.json()["revoked"] == 1 and r.json()["invited"]
    assert not await can_use(console, org["slug"], token)
    await accept(console, org["slug"], r.json()["token"])  # the successor can sign in


async def test_revoke_and_invite_the_same_person_is_refused(console: AsyncClient) -> None:
    org, _email, token = await accepted_org(console)
    r = await change(console, org["id"], send_invitation=True, revoke_current=True)
    assert r.status_code == 422 and r.json()["error"]["code"] == "CONFLICTING_ADMIN_ACTIONS"
    assert await can_use(console, org["slug"], token)  # nothing was changed


async def test_inviting_an_active_admin_is_refused(console: AsyncClient) -> None:
    org, _email, _token = await accepted_org(console)
    r = await change(console, org["id"], send_invitation=True)
    assert r.status_code == 422 and r.json()["error"]["code"] == "ALREADY_ACTIVATED"


async def test_inviting_a_revoked_admin_restores_access(console: AsyncClient) -> None:
    org, email, _token = await accepted_org(console)
    assert (await change(console, org["id"], revoke_current=True)).status_code == 200
    r = await change(console, org["id"], send_invitation=True)
    assert r.status_code == 200 and r.json()["invited"], r.text
    await accept(console, org["slug"], r.json()["token"])
    assert await admin_token(console, org["slug"], email)


async def test_revoking_a_pending_admin_kills_the_old_link(console: AsyncClient) -> None:
    created = await create(console)
    org, first = created["organization"], created["invitation"]
    r = await change(
        console,
        org["id"],
        admin_email=new_email(),
        admin_full_name="Corrected",
        send_invitation=True,
        revoke_current=True,
    )
    assert r.status_code == 200, r.text
    old = await console.post(
        "/api/v1/auth/accept-invitation",
        headers={"X-Tenant-Slug": org["slug"]},
        json={"token": first["token"], "password": PASSWORD},
    )
    assert old.status_code >= 400


async def test_a_registered_email_is_refused_and_changes_nothing(console: AsyncClient) -> None:
    org, _email, token = await accepted_org(console)
    other = await create(console)
    r = await change(
        console,
        org["id"],
        admin_email=other["invitation"]["email"],
        admin_full_name="Someone",
        revoke_current=True,
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "ADMIN_EMAIL_IN_USE"
    assert await can_use(console, org["slug"], token)  # the revoke did not happen either

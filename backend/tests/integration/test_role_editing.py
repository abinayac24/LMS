"""Editable custom roles, role status, delegation limits, and clean new institutions.

(Written together with the feature; run it with the rest of the integration suite.)
"""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.db.tenant_context import bind_tenant
from app.modules.tenants.provisioning import create_tenant, provision_system_roles
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData
from tests.integration.test_institution_people import (
    PASSWORD,
    Client,
    admin_of,
    settle,
)

pytestmark = pytest.mark.integration


async def _custom_role(admin: Client, name: str, permissions: list[str]) -> dict[str, Any]:
    return await admin.ok("POST", "/roles", {"name": name, "permissions": permissions}, status=201)


async def _holder(admin: Client, role: dict[str, Any], name: str = "Holder") -> Client:
    """A staff account that holds ONLY the custom role (plus the baseline staff role)."""
    email = f"{uuid.uuid4().hex[:10]}@staff.test"
    await admin.ok(
        "POST", "/users", {"email": email, "fullName": name, "password": PASSWORD}, status=201
    )
    user = (await admin.get("/users", q=email)).json()["data"][0]
    await admin.ok(
        "POST",
        "/role-assignments",
        {"userId": user["id"], "roleId": role["id"], "scopeType": "tenant"},
        status=201,
    )
    login = await admin.api.post(
        "/api/v1/auth/login",
        headers=admin.tenant.headers,
        json={"email": email, "password": PASSWORD},
    )
    token = login.json()["data"]["accessToken"]
    await settle(admin.api, admin.tenant, token)
    return Client(admin.api, admin.tenant, token)


async def test_new_institution_starts_without_master_data(
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    slug = f"fresh-{uuid.uuid4().hex[:8]}"
    async with owner_sessions() as session:
        tenant_id = await create_tenant(session, name="Fresh College", slug=slug)
        await session.commit()
        await bind_tenant(session, tenant_id)
        await provision_system_roles(session, tenant_id)
        await session.commit()
        for table in (
            "campuses",
            "departments",
            "qualifications",
            "programs",
            "academic_years",
            "semesters",
            "batches",
            "sections",
            "calendar_events",
            "student_profiles",
            "faculty_profiles",
            "institution_settings",
        ):
            count = (await session.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one()
            assert count == 0, f"{table} should start empty, found {count}"
        # the mandatory system roles do exist, and none of them is a custom role
        custom = (
            await session.execute(text("SELECT count(*) FROM roles WHERE NOT is_system"))
        ).scalar_one()
        system = (
            await session.execute(text("SELECT count(*) FROM roles WHERE is_system"))
        ).scalar_one()
        assert custom == 0 and system > 0
        keys = set((await session.execute(text("SELECT key FROM roles"))).scalars())
        assert keys == {"institution_admin", "staff", "student"}  # no other predefined role


async def test_role_can_be_edited_while_assigned_and_holders_follow(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    role = await _custom_role(admin, "Campus Viewer", ["campus.view"])
    assert role["status"] == "active" and role["key"].startswith("campus_viewer")
    holder = await _holder(admin, role)
    assert (await holder.get("/campuses")).status_code == 200
    assert (await holder.get("/departments")).status_code == 403

    # permissions change while the role is assigned: no assignment is lost, effect is immediate
    edited = await admin.ok(
        "PATCH",
        f"/roles/{role['id']}",
        {
            "name": "Campus and Department Viewer",
            "description": "Read access",
            "permissions": ["campus.view", "department.view"],
        },
    )
    assert edited["id"] == role["id"] and edited["key"] == role["key"]  # stable references
    assert edited["name"] == "Campus and Department Viewer" and edited["userCount"] == 1
    assert (await holder.get("/departments")).status_code == 200
    removed = await admin.ok("PATCH", f"/roles/{role['id']}", {"permissions": ["department.view"]})
    assert removed["assignmentCount"] == 1
    assert (await holder.get("/campuses")).status_code == 403

    # the new name is shown wherever the role is referenced
    me = await holder.ok("GET", "/auth/me")
    assert "Campus and Department Viewer" in {r["name"] for r in me["roles"]}

    # duplicate names are refused, system roles stay immutable
    other = await _custom_role(admin, "Another Role", ["campus.view"])
    dup = await admin.call(
        "PATCH", f"/roles/{other['id']}", {"name": "campus and department viewer"}
    )
    assert dup.status_code == 409
    system = next(r for r in await admin.ok("GET", "/roles") if r["isSystem"])
    locked = await admin.call("PATCH", f"/roles/{system['id']}", {"name": "Hacked"})
    assert locked.status_code == 422 and locked.json()["error"]["code"] == "SYSTEM_ROLE_IMMUTABLE"


async def test_inactive_role_grants_nothing_but_keeps_assignments(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    role = await _custom_role(admin, "Temp Viewer", ["campus.view"])
    holder = await _holder(admin, role)
    assert (await holder.get("/campuses")).status_code == 200

    off = await admin.ok("PATCH", f"/roles/{role['id']}", {"status": "inactive"})
    assert off["status"] == "inactive" and off["assignmentCount"] == 1  # assignment kept
    assert (await holder.get("/campuses")).status_code == 403  # but nothing granted
    again = await admin.call(
        "POST",
        "/role-assignments",
        {"userId": str(uuid.uuid4()), "roleId": role["id"], "scopeType": "tenant"},
    )
    assert again.status_code in (400, 422)  # inactive roles cannot be assigned

    on = await admin.ok("PATCH", f"/roles/{role['id']}", {"status": "active"})
    assert on["status"] == "active"
    assert (await holder.get("/campuses")).status_code == 200  # access restored as it was

    in_use = await admin.call("DELETE", f"/roles/{role['id']}")
    assert in_use.status_code == 409  # assigned roles are never deleted silently


async def test_role_changes_respect_delegation_and_self_lockout(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    manager_role = await _custom_role(
        admin, "Role Manager", ["access.role.read", "access.role.manage", "campus.view"]
    )
    manager = await _holder(admin, manager_role, "Manager")

    # a manager cannot grant what they do not hold
    greedy = await manager.call(
        "POST", "/roles", {"name": "Greedy", "permissions": ["people.student.read"]}
    )
    assert greedy.status_code == 422 and greedy.json()["error"]["code"] == "PRIVILEGE_ESCALATION"

    # ... and cannot cut their own last way to manage roles
    lock = await manager.call(
        "PATCH",
        f"/roles/{manager_role['id']}",
        {"permissions": ["access.role.read", "campus.view"]},
    )
    assert lock.status_code == 422 and lock.json()["error"]["code"] == "LAST_ADMIN_ACCESS"
    lock = await manager.call("PATCH", f"/roles/{manager_role['id']}", {"status": "inactive"})
    assert lock.status_code == 422 and lock.json()["error"]["code"] == "LAST_ADMIN_ACCESS"

    # a role beyond their authority cannot be edited by them, but the institution admin can
    strong = await _custom_role(admin, "Strong", ["campus.view", "people.student.read"])
    beyond = await manager.call("PATCH", f"/roles/{strong['id']}", {"name": "Taken Over"})
    assert beyond.status_code == 422 and beyond.json()["error"]["code"] == "PRIVILEGE_ESCALATION"
    assert (
        await admin.call("PATCH", f"/roles/{strong['id']}", {"name": "Still Strong"})
    ).status_code == 200

    # a real permission change by the institution admin (the manager's attempts above were refused,
    # and refusals emit no change event)
    await admin.ok("PATCH", f"/roles/{strong['id']}", {"permissions": ["campus.view"]})

    # every change is audited with before/after
    events = (await admin.get("/institution/audit", pageSize=100, action="access.role")).json()[
        "data"
    ]
    actions = {e["action"] for e in events}
    assert {
        "access.role.created",
        "access.role.updated",
        "access.role.permissions_changed",
    } <= actions


async def test_roles_are_isolated_per_institution(
    api: AsyncClient, make_tenant: Callable[..., Any]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    admin_a, admin_b = await admin_of(api, a), await admin_of(api, b)
    role = await _custom_role(admin_a, "Only In A", ["campus.view"])
    assert (await admin_b.call("GET", f"/roles/{role['id']}")).status_code == 404
    assert (
        await admin_b.call("PATCH", f"/roles/{role['id']}", {"name": "Stolen"})
    ).status_code == 404
    assert "Only In A" not in {r["name"] for r in await admin_b.ok("GET", "/roles")}

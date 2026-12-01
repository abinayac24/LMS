"""Authorization engine against a real database and Redis."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from app.authz.cache import PermissionCache
from app.authz.dependencies import require_permission
from app.authz.engine import Authorizer
from app.authz.permissions import PERMISSIONS, P
from app.authz.registry import AuthzRegistry, register_builtin_policies
from app.authz.system_roles import FACULTY, INSTITUTION_ADMIN, STUDENT
from app.authz.types import ResourceRef
from app.core.errors import ForbiddenError, NotFoundError
from app.db.tenant_context import bind_tenant
from app.modules.identity.models import Role, UserRole
from fastapi import APIRouter, Depends
from httpx import AsyncClient
from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, access_token, make_settings, running_app

pytestmark = pytest.mark.integration


async def _me(api: AsyncClient, tenant: TenantData, role: str) -> dict[str, Any]:
    token = await access_token(api, tenant, role)
    r = await api.get(
        "/api/v1/auth/me", headers={**tenant.headers, "Authorization": f"Bearer {token}"}
    )
    return r.json()["data"]  # type: ignore[no-any-return]


async def test_role_permission_matrix(api: AsyncClient, make_tenant: Callable[..., Any]) -> None:
    t: TenantData = await make_tenant()
    admin = set((await _me(api, t, "admin"))["permissions"])
    faculty = set((await _me(api, t, "faculty"))["permissions"])
    student = set((await _me(api, t, "student"))["permissions"])

    assert admin == {p.key for p in PERMISSIONS} == set(INSTITUTION_ADMIN.permissions)
    assert faculty == set(FACULTY.permissions)
    assert student == set(STUDENT.permissions)

    # Faculty never get administration; students never get staff permissions.
    for forbidden in (
        P.PEOPLE_USER_MANAGE,
        P.ACCESS_ROLE_MANAGE,
        P.AUDIT_READ,
        P.LMS_COURSE_MANAGE,
    ):
        assert forbidden not in student
    for forbidden in (
        P.PEOPLE_USER_MANAGE,
        P.ACCESS_ROLE_MANAGE,
        P.AUDIT_READ,
        P.INSTITUTION_PROFILE_UPDATE,
    ):
        assert forbidden not in faculty


async def test_require_permission_dependency_over_http(make_tenant: Callable[..., Any]) -> None:
    t: TenantData = await make_tenant()
    router = APIRouter()

    @router.get("/_probe/admin-only")
    async def admin_only(
        ctx: Any = Depends(require_permission(P.PEOPLE_USER_MANAGE)),
    ) -> dict[str, str]:
        return {"ok": "yes"}

    @router.get("/_probe/dashboard")
    async def dashboard(ctx: Any = Depends(require_permission(P.DASHBOARD_VIEW))) -> dict[str, str]:
        return {"ok": "yes"}

    async with running_app() as (app, client):
        app.include_router(router, prefix="/api/v1")  # type: ignore[attr-defined]
        tokens = {r: await access_token(client, t, r) for r in ("admin", "faculty", "student")}

        def auth(role: str) -> dict[str, str]:
            return {**t.headers, "Authorization": f"Bearer {tokens[role]}"}

        assert (
            await client.get("/api/v1/_probe/admin-only", headers=auth("admin"))
        ).status_code == 200
        for role in ("faculty", "student"):
            denied = await client.get("/api/v1/_probe/admin-only", headers=auth(role))
            assert denied.status_code == 403 and denied.json()["error"]["code"] == "FORBIDDEN"
        anonymous = await client.get("/api/v1/_probe/admin-only", headers=t.headers)
        assert anonymous.status_code == 401
        for role in ("admin", "faculty", "student"):
            assert (
                await client.get("/api/v1/_probe/dashboard", headers=auth(role))
            ).status_code == 200


def _course_registry(
    courses: dict[uuid.UUID, dict[str, uuid.UUID]],
) -> AuthzRegistry:
    reg = AuthzRegistry()

    async def resolve_course(_s: AsyncSession, course_id: uuid.UUID) -> dict[str, uuid.UUID] | None:
        return courses.get(course_id)

    reg.register_scope_resolver("course", resolve_course)
    register_builtin_policies(reg)
    return reg


async def _authorizer(
    sessions: async_sessionmaker[AsyncSession],
    tenant: TenantData,
    role: str,
    reg: AuthzRegistry | None = None,
    cache: PermissionCache | None = None,
) -> tuple[Authorizer, AsyncSession]:
    session = sessions()
    await bind_tenant(session, tenant.id, tenant.people[role].user_id)
    return Authorizer(session, cache, tenant.id, tenant.people[role].user_id, reg), session


async def test_abac_faculty_only_reaches_resources_in_their_scope(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    mine, theirs, orphan = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    reg = _course_registry(
        {
            mine: {"course": mine, "department": t.department_id},
            theirs: {"course": theirs, "department": uuid.uuid4()},  # other department
        }
    )
    faculty, s1 = await _authorizer(app_sessions, t, "faculty", reg)
    admin, s2 = await _authorizer(app_sessions, t, "admin", reg)
    try:
        await faculty.authorize(P.LMS_COURSE_MANAGE, ResourceRef("course", mine))  # in scope
        with pytest.raises(NotFoundError):  # exists, but out of scope -> indistinguishable
            await faculty.authorize(P.LMS_COURSE_MANAGE, ResourceRef("course", theirs))
        with pytest.raises(NotFoundError):  # does not exist
            await faculty.authorize(P.LMS_COURSE_MANAGE, ResourceRef("course", orphan))
        # admin is tenant-wide, but a non-existent resource is still not found? (tenant scope
        # short-circuits: existence is the repository's job) - admin may pass the gate.
        await admin.authorize(P.LMS_COURSE_MANAGE, ResourceRef("course", theirs))
    finally:
        await s1.close()
        await s2.close()


async def test_deny_by_default_without_resolver_or_permission(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    empty = AuthzRegistry()
    faculty, s1 = await _authorizer(app_sessions, t, "faculty", empty)
    student, s2 = await _authorizer(app_sessions, t, "student", empty)
    try:
        with pytest.raises(NotFoundError):  # scoped permission, nobody can resolve the type
            await faculty.authorize(P.LMS_COURSE_READ, ResourceRef("course", uuid.uuid4()))
        with pytest.raises(ForbiddenError):  # RBAC: student lacks the permission entirely
            await student.authorize(P.LMS_COURSE_MANAGE, ResourceRef("course", uuid.uuid4()))
        with pytest.raises(ForbiddenError):  # unknown permission keys are never granted
            await student.require("made.up.permission")
    finally:
        await s1.close()
        await s2.close()


async def test_scope_filter_for_collection_endpoints(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    faculty, s1 = await _authorizer(app_sessions, t, "faculty")
    admin, s2 = await _authorizer(app_sessions, t, "admin")
    student, s3 = await _authorizer(app_sessions, t, "student")
    try:
        f = await faculty.scope_filter(P.PEOPLE_STUDENT_READ)
        assert not f.unrestricted and f.ids_by_type == {"department": {t.department_id}}
        assert (await admin.scope_filter(P.PEOPLE_STUDENT_READ)).unrestricted
        assert (await student.scope_filter(P.PEOPLE_STUDENT_READ)).is_empty
    finally:
        for s in (s1, s2, s3):
            await s.close()


async def test_resource_policy_ownership(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    reg = AuthzRegistry()
    register_builtin_policies(reg)
    student, s = await _authorizer(app_sessions, t, "student", reg)
    try:
        own = ResourceRef("self", uuid.uuid4(), owner_user_id=t.people["student"].user_id)
        other = ResourceRef("self", uuid.uuid4(), owner_user_id=t.people["admin"].user_id)
        await student.authorize(P.SELF_PROFILE_MANAGE, own)
        with pytest.raises(NotFoundError):
            await student.authorize(P.SELF_PROFILE_MANAGE, other)
    finally:
        await s.close()


async def test_expired_and_future_assignments_grant_nothing(
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    async with owner_sessions() as o:
        await bind_tenant(o, t.id)
        await o.execute(
            text(
                "UPDATE user_roles SET valid_from = now() - interval '2 hours', valid_to = now() - interval '1 hour' WHERE user_id = :u"
            ),
            {"u": t.people["student"].user_id},
        )
        await o.execute(
            text("UPDATE user_roles SET valid_from = now() + interval '1 hour' WHERE user_id = :u"),
            {"u": t.people["faculty"].user_id},
        )
        await o.commit()
    for role in ("student", "faculty"):
        az, s = await _authorizer(app_sessions, t, role)
        try:
            assert await az.permissions() == set(), role
        finally:
            await s.close()


async def test_other_tenants_grants_are_invisible(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    session = app_sessions()
    try:
        await bind_tenant(session, b.id)  # tenant B context, tenant A's admin id
        az = Authorizer(session, None, b.id, a.people["admin"].user_id)
        assert await az.permissions() == set()
        assert not await az.has_permission(P.PEOPLE_USER_MANAGE)
    finally:
        await session.close()


async def test_permission_cache_and_invalidation(
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
    app_sessions: async_sessionmaker[AsyncSession],
) -> None:
    from app.queue.redis import create_redis

    t: TenantData = await make_tenant()
    redis = create_redis(make_settings().redis_url)
    await redis.flushdb()
    cache = PermissionCache(redis, ttl_seconds=60)
    student_id = t.people["student"].user_id

    try:
        az, s = await _authorizer(app_sessions, t, "student", cache=cache)
        before = await az.permissions()
        assert P.LMS_COURSE_READ not in before
        assert await cache.get(t.id, student_id) is not None  # populated

        # Grant a new role directly in the DB (e.g. an admin action in another process).
        async with owner_sessions() as o:
            await bind_tenant(o, t.id)
            faculty_role = await o.scalar(select(Role.id).where(Role.key == "faculty"))
            await o.execute(
                insert(UserRole).values(
                    id=uuid.uuid4(),
                    tenant_id=t.id,
                    user_id=student_id,
                    role_id=faculty_role,
                    scope_type="department",
                    scope_id=t.department_id,
                )
            )
            await o.commit()

        stale, s2 = await _authorizer(app_sessions, t, "student", cache=cache)
        assert P.LMS_COURSE_READ not in await stale.permissions()  # served from cache

        await cache.invalidate_user(t.id, student_id)
        fresh, s3 = await _authorizer(app_sessions, t, "student", cache=cache)
        assert P.LMS_COURSE_READ in await fresh.permissions()

        # Tenant-wide invalidation orphans every cached entry.
        await cache.invalidate_tenant(t.id)
        assert await cache.get(t.id, student_id) is None
        for session in (s, s2, s3):
            await session.close()
    finally:
        await redis.aclose()


async def test_cache_outage_falls_back_to_database(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    class BrokenRedis:
        async def get(self, *_: Any) -> None:
            raise ConnectionError("redis down")

        set = delete = incr = get

    t: TenantData = await make_tenant()
    az, s = await _authorizer(app_sessions, t, "admin", cache=PermissionCache(BrokenRedis(), 60))
    try:
        assert P.PEOPLE_USER_MANAGE in await az.permissions()
    finally:
        await s.close()

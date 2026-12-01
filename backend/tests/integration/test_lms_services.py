"""Phase 1: reusable LMS services and the job-context builder.

The services must flush but never commit (the caller owns the transaction), and the job context
must re-check the user, tenant and permissions against the database.
"""

from collections.abc import Callable
from typing import Any

import pytest
from app.authz.permissions import P
from app.core.errors import ForbiddenError, NotFoundError, TenantError
from app.db.tenant_context import bind_tenant
from app.modules.lms.models import Course
from app.modules.lms.schemas import CourseCreate, LessonCreate, ModuleCreate, SectionCreate
from app.modules.lms.services import courses as course_svc
from app.modules.lms.services import job_context
from app.modules.lms.services import lessons as lesson_svc
from app.modules.lms.services import structure as structure_svc
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.integration.conftest import TenantData, make_settings

pytestmark = pytest.mark.integration


async def _ctx(
    sessions: async_sessionmaker[AsyncSession], t: TenantData, role: str, *perms: str
) -> tuple[Any, AsyncSession]:
    session = sessions()
    ctx = await job_context.build_job_context(
        session,
        make_settings(),
        tenant_id=t.id,
        user_id=t.people[role].user_id,
        permissions=perms,
    )
    return ctx, session


async def test_services_flush_but_never_commit(
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    ctx, session = await _ctx(app_sessions, t, "admin", P.COURSE_CREATE, P.COURSE_CONTENT_MANAGE)
    async with session:
        course = await course_svc.create_course(ctx, CourseCreate(title="Svc course", code="svc-1"))
        module = await structure_svc.create_module(ctx, course.id, ModuleCreate(title="M1"))
        await structure_svc.create_section(ctx, course.id, module.id, SectionCreate(title="S1"))
        lesson = await lesson_svc.create_lesson(
            ctx, course.id, LessonCreate(module_id=module.id, title="L1", lesson_type="text")
        )
        assert course.code == "SVC-1" and lesson.draft_revision_id is not None
        # visible inside the open transaction (flushed) ...
        inside = (await session.execute(select(func.count()).select_from(Course))).scalar_one()
        assert inside == 1
        # ... but not committed: another connection sees nothing
        async with owner_sessions() as other:
            await bind_tenant(other, t.id)
            seen = (await other.execute(text("SELECT count(*) FROM courses"))).scalar_one()
            assert seen == 0
        await session.rollback()
    async with owner_sessions() as other:
        await bind_tenant(other, t.id)
        assert (await other.execute(text("SELECT count(*) FROM courses"))).scalar_one() == 0


async def test_job_context_rejects_missing_permission(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    t: TenantData = await make_tenant()
    async with app_sessions() as session:
        with pytest.raises(ForbiddenError):
            await job_context.build_job_context(
                session,
                make_settings(),
                tenant_id=t.id,
                user_id=t.people["student"].user_id,
                permissions=[P.COURSE_CREATE],
            )


async def test_job_context_rejects_deactivated_user_and_inactive_tenant(
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        await s.execute(
            text("UPDATE users SET status = 'disabled' WHERE id = :u"),
            {"u": t.people["admin"].user_id},
        )
        await s.commit()
    async with app_sessions() as session:
        with pytest.raises(ForbiddenError) as err:
            await job_context.build_job_context(
                session, make_settings(), tenant_id=t.id, user_id=t.people["admin"].user_id
            )
        assert err.value.code == "ACCOUNT_INACTIVE"

    other: TenantData = await make_tenant()
    async with owner_sessions() as s:
        await s.execute(
            text("UPDATE tenants SET status = 'suspended' WHERE id = :t"), {"t": other.id}
        )
        await s.commit()
    async with app_sessions() as session:
        with pytest.raises(TenantError):
            await job_context.build_job_context(
                session, make_settings(), tenant_id=other.id, user_id=other.people["admin"].user_id
            )


async def test_job_context_never_crosses_tenants(
    make_tenant: Callable[..., Any], app_sessions: async_sessionmaker[AsyncSession]
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    async with app_sessions() as session:
        # tenant A's id with tenant B's user: RLS hides the membership -> refused
        with pytest.raises(ForbiddenError):
            await job_context.build_job_context(
                session, make_settings(), tenant_id=a.id, user_id=b.people["admin"].user_id
            )


# ------------------------------------------------------------------ Phase 1 step 2 (written, not run)
async def test_bulk_collector_writes_one_summary_and_keeps_other_audit(
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    import uuid

    from app.modules.audit.bulk import BulkAuditCollector

    t: TenantData = await make_tenant()
    collector = BulkAuditCollector(import_id=uuid.uuid4())
    async with app_sessions() as session:
        job = await job_context.JobAuthorization.start(
            session,
            make_settings(),
            tenant_id=t.id,
            user_id=t.people["admin"].user_id,
            permissions=[P.COURSE_CREATE, P.COURSE_CONTENT_MANAGE],
            audit_collector=collector,
        )
        ctx = job.ctx
        course = await course_svc.create_course(ctx, CourseCreate(title="Bulk", code="bulk-1"))
        module = await structure_svc.create_module(ctx, course.id, ModuleCreate(title="M"))
        for i in range(5):
            await lesson_svc.create_lesson(
                ctx, course.id, LessonCreate(module_id=module.id, title=f"L{i}", lesson_type="text")
            )
        assert collector.absorbed == 7  # course + module + 5 lessons
        await collector.flush_summary(
            session, tenant_id=t.id, actor_user_id=ctx.user_id, meta=ctx.meta
        )
        await session.commit()
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        rows = (
            await s.execute(
                text("SELECT action, entity_id FROM audit_events WHERE action LIKE 'lms.%'")
            )
        ).all()
        assert [r[0] for r in rows] == ["lms.course.imported"]
        assert rows[0][1] == course.id
        events = (
            await s.execute(
                text("SELECT event_type FROM outbox_events WHERE event_type LIKE 'lms.%'")
            )
        ).all()
        assert [e[0] for e in events] == ["lms.course.imported"]


def test_collector_only_absorbs_routine_successful_events() -> None:
    import uuid

    from app.modules.audit.bulk import BulkAuditCollector

    c = BulkAuditCollector(import_id=uuid.uuid4())
    assert c.absorb("lms.lesson.created", "course_lesson", None)
    assert not c.absorb("lms.lesson.created", "course_lesson", None, outcome="denied")
    for action in ("lms.lesson.published", "lms.course.published", "auth.permission_denied"):
        assert not c.absorb(action, "x", None)
    assert c.absorbed == 1


async def test_revalidate_stops_a_job_when_the_user_is_deactivated(
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    async with app_sessions() as session:
        job = await job_context.JobAuthorization.start(
            session,
            make_settings(),
            tenant_id=t.id,
            user_id=t.people["admin"].user_id,
            permissions=[P.COURSE_CREATE],
        )
        await job.revalidate()  # still fine
        await session.commit()
        async with owner_sessions() as s:
            await bind_tenant(s, t.id)
            await s.execute(
                text("UPDATE tenant_memberships SET status = 'suspended' WHERE user_id = :u"),
                {"u": t.people["admin"].user_id},
            )
            await s.commit()
        with pytest.raises(ForbiddenError):
            await job.revalidate()
        assert job.revalidations == 1


# ------------------------------------------------------------------ validation additions
async def _lms_rows(owner_sessions: async_sessionmaker[AsyncSession], t: TenantData) -> Any:
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        audit_rows = (
            await s.execute(
                text(
                    "SELECT action, outcome FROM audit_events "
                    "WHERE action LIKE 'lms.%' ORDER BY action"
                )
            )
        ).all()
        events = (
            await s.execute(
                text("SELECT event_type FROM outbox_events WHERE event_type LIKE 'lms.%'")
            )
        ).all()
    return [tuple(r) for r in audit_rows], [e[0] for e in events]


async def test_api_requests_keep_per_operation_audit_and_outbox(
    api: Any,
    make_tenant: Callable[..., Any],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    from tests.integration.test_institution_people import admin_of
    from tests.integration.test_lms_structure import new_course, new_module

    t: TenantData = await make_tenant()
    admin = await admin_of(api, t)
    course = await new_course(admin, "API-1")
    await new_module(admin, course["id"], "Module 1")
    audit_rows, events = await _lms_rows(owner_sessions, t)
    assert {a for a, _ in audit_rows} == {"lms.course.created", "lms.module.created"}
    assert sorted(events) == ["lms.course.created", "lms.module.created"]


async def test_collector_passes_refusals_through_and_failed_summary_has_no_outbox(
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    import uuid

    from app.modules.audit.bulk import BulkAuditCollector
    from app.modules.crud.toolkit import audit

    t: TenantData = await make_tenant()
    collector = BulkAuditCollector(import_id=uuid.uuid4())
    async with app_sessions() as session:
        ctx = (
            await job_context.JobAuthorization.start(
                session,
                make_settings(),
                tenant_id=t.id,
                user_id=t.people["admin"].user_id,
                audit_collector=collector,
            )
        ).ctx
        # a refusal is written normally (never absorbed) and never reaches the outbox
        await audit(ctx, "lms.lesson.created", "course_lesson", None, outcome="denied")
        # a security-relevant success outside the allow-list is written + emitted normally
        await audit(ctx, "lms.course.published", "course", None)
        # a routine one is absorbed
        await audit(ctx, "lms.lesson.created", "course_lesson", None)
        assert collector.absorbed == 1
        await collector.flush_summary(
            session,
            tenant_id=t.id,
            actor_user_id=ctx.user_id,
            meta=ctx.meta,
            outcome="failed",
            reason="IMPORT_FAILED",
        )
        await session.commit()
    audit_rows, events = await _lms_rows(owner_sessions, t)
    assert ("lms.lesson.created", "denied") in audit_rows
    assert ("lms.course.published", "success") in audit_rows
    assert ("lms.course.imported", "failed") in audit_rows
    assert ("lms.lesson.created", "success") not in audit_rows
    assert sorted(events) == ["lms.course.published"]  # no event for the failed summary / refusal


async def test_revalidation_detects_revoked_permission_and_blocks_further_work(
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    t: TenantData = await make_tenant()
    async with app_sessions() as session:
        job = await job_context.JobAuthorization.start(
            session,
            make_settings(),
            tenant_id=t.id,
            user_id=t.people["admin"].user_id,
            permissions=[P.COURSE_CREATE, P.COURSE_CONTENT_MANAGE],
        )
        ctx = job.ctx
        course = await course_svc.create_course(ctx, CourseCreate(title="Rev", code="rev-1"))
        course_id = course.id  # read before commit expires the instance
        await session.commit()
        # the role assignment is revoked while the job is running (no Redis cache in this test)
        async with owner_sessions() as s:
            await bind_tenant(s, t.id)
            await s.execute(
                text("DELETE FROM user_roles WHERE user_id = :u"),
                {"u": t.people["admin"].user_id},
            )
            await s.commit()
        with pytest.raises(ForbiddenError):
            await job.revalidate()
        # the context's authorizer is now the fresh one: further service calls are refused too
        with pytest.raises((ForbiddenError, NotFoundError)):
            await structure_svc.create_module(ctx, course_id, ModuleCreate(title="Nope"))
        await session.rollback()
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        assert (await s.execute(text("SELECT count(*) FROM course_modules"))).scalar_one() == 0


async def test_revalidation_detects_revocation_through_the_redis_invalidation_path(
    make_tenant: Callable[..., Any],
    app_sessions: async_sessionmaker[AsyncSession],
    owner_sessions: async_sessionmaker[AsyncSession],
) -> None:
    """Production-style revocation: ``people.access.revoke_role_scope`` deletes the assignment and
    calls ``invalidate_user`` (Redis). A running job whose grants are cached must notice."""
    from app.modules.people.access import revoke_role_scope
    from app.queue.redis import create_redis

    t: TenantData = await make_tenant()
    settings = make_settings()
    redis = create_redis(settings.redis_url)
    user_id = t.people["admin"].user_id
    try:
        async with app_sessions() as job_session, app_sessions() as admin_session:
            job = await job_context.JobAuthorization.start(
                job_session,
                settings,
                tenant_id=t.id,
                user_id=user_id,
                permissions=[P.COURSE_CREATE, P.COURSE_CONTENT_MANAGE],
                redis=redis,
            )
            course_id = (
                await course_svc.create_course(job.ctx, CourseCreate(title="Redis", code="rds-1"))
            ).id
            await job_session.commit()
            # the job's grants are cached in Redis, and a normal revalidation still passes
            cache = job.ctx.authz.cache
            assert cache is not None and await cache.get(t.id, user_id) is not None
            await job.revalidate()
            await job_session.commit()

            # an administrator revokes the role through the production helper (same Redis)
            revoker = await job_context.JobAuthorization.start(
                admin_session,
                settings,
                tenant_id=t.id,
                user_id=user_id,
                redis=redis,
            )
            await revoke_role_scope(revoker.ctx, user_id, "institution_admin", "tenant", None)
            await admin_session.commit()
            assert await cache.get(t.id, user_id) is None  # invalidated

            with pytest.raises(ForbiddenError):
                await job.revalidate()
            # the swapped-in authorizer keeps refusing: no further unauthorized work
            with pytest.raises((ForbiddenError, NotFoundError)):
                await structure_svc.create_module(job.ctx, course_id, ModuleCreate(title="No"))
            await job_session.rollback()
    finally:
        await redis.aclose()
    async with owner_sessions() as s:
        await bind_tenant(s, t.id)
        assert (await s.execute(text("SELECT count(*) FROM courses"))).scalar_one() == 1
        assert (await s.execute(text("SELECT count(*) FROM course_modules"))).scalar_one() == 0

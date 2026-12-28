"""ARQ worker entry point (``arq app.workers.settings.WorkerSettings``; see docker-compose).

Jobs
* ``dispatch_outbox`` - every 10 seconds: deliver pending domain events (tenant by tenant).
* ``dispatch_invitations`` - every 10 seconds: email queued student credentials (tenant by tenant).
* ``purge_idempotency`` - hourly: drop expired idempotency keys (tenant by tenant).
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from arq import cron
from arq.connections import RedisSettings
from arq.worker import func
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import create_engine, create_session_factory
from app.db.tenant_context import bind_tenant
from app.modules.crud.idempotency import TTL
from app.modules.lms.services.moodle_submissions import process as process_moodle
from app.modules.outbox.models import IdempotencyKey
from app.modules.tenants.models import Tenant
from app.workers.assessment_expiry import expire_attempts
from app.workers.coursework_notifications import (
    activate_scheduled,
    cleanup_orphan_uploads,
    remind_due_soon,
)
from app.workers.dataset_setup import process_item, process_run
from app.workers.imports import import_course_package, validate_package
from app.workers.inapp_notifications import notify_due_soon, purge_notifications
from app.workers.invitations import deliver_all
from app.workers.moodle_import import process_import as process_moodle_import
from app.workers.outbox import dispatch_all

logger = get_logger(__name__)


async def on_startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging(settings.log_level, json_logs=True)
    engine = create_engine(settings)  # runtime role lms_app: forced RLS applies to the worker too
    ctx["settings"] = settings
    ctx["engine"] = engine
    ctx["factory"] = create_session_factory(engine)


async def on_shutdown(ctx: dict[str, Any]) -> None:
    await ctx["engine"].dispose()


async def dispatch_outbox(ctx: dict[str, Any]) -> int:
    results = await dispatch_all(ctx["factory"], ctx["settings"])
    total = sum(results.values())
    if total:
        logger.info("outbox_dispatched", events=total, tenants=len(results))
    return total


async def dispatch_invitations(ctx: dict[str, Any]) -> int:
    results = await deliver_all(ctx["factory"], ctx["settings"])
    return sum(results.values())


async def purge_idempotency(ctx: dict[str, Any]) -> int:
    factory = ctx["factory"]
    async with factory() as session:
        tenant_ids = list((await session.execute(select(Tenant.id))).scalars())
    removed = 0
    for tenant_id in tenant_ids:
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            result = await session.execute(
                delete(IdempotencyKey).where(IdempotencyKey.created_at < datetime.now(UTC) - TTL)
            )
            removed += result.rowcount or 0
            await session.commit()
    return removed


async def validate_import_package(ctx: dict[str, Any], tenant_id: str, import_id: str) -> str:
    """Validate and extract one uploaded import package (see ``app.workers.imports``)."""
    return await validate_package(
        ctx["factory"], ctx["settings"], uuid.UUID(tenant_id), uuid.UUID(import_id)
    )


async def import_course_job(ctx: dict[str, Any], tenant_id: str, import_id: str) -> str:
    """Import one validated package as a draft course (see ``app.workers.imports``)."""
    return await import_course_package(
        ctx["factory"], ctx["settings"], uuid.UUID(tenant_id), uuid.UUID(import_id)
    )


async def process_moodle_submission(ctx: dict[str, Any], tenant_id: str, submission_id: str) -> str:
    """Scan, convert and validate one uploaded Moodle backup (see `services/moodle_submissions`)."""
    return await process_moodle(
        ctx["factory"], ctx["settings"], uuid.UUID(tenant_id), uuid.UUID(submission_id)
    )


async def run_moodle_submission_import(
    ctx: dict[str, Any], tenant_id: str, submission_id: str
) -> str:
    """Import one platform-approved Moodle submission as a draft course (see ``app.workers.moodle_import``)."""
    return await process_moodle_import(
        ctx["factory"], ctx["settings"], uuid.UUID(tenant_id), uuid.UUID(submission_id)
    )


async def run_dataset_setup_item(ctx: dict[str, Any], tenant_id: str, item_id: str) -> str:
    """Process one default dataset of one institution (see ``app.workers.dataset_setup``)."""
    return await process_item(
        ctx["factory"], ctx["settings"], uuid.UUID(tenant_id), uuid.UUID(item_id)
    )


async def run_dataset_update_run(ctx: dict[str, Any], tenant_id: str, run_id: str) -> str:
    """Import a newer dataset version as a separate draft course (an ``update_copy`` run)."""
    return await process_run(
        ctx["factory"], ctx["settings"], uuid.UUID(tenant_id), uuid.UUID(run_id)
    )


async def coursework_activate_scheduled(ctx: dict[str, Any]) -> int:
    return await activate_scheduled(ctx["factory"])


async def coursework_remind_due_soon(ctx: dict[str, Any]) -> int:
    return await remind_due_soon(ctx["factory"], ctx["settings"])


async def coursework_cleanup_uploads(ctx: dict[str, Any]) -> int:
    return await cleanup_orphan_uploads(ctx["factory"], ctx["settings"])


async def inapp_due_soon(ctx: dict[str, Any]) -> int:
    return await notify_due_soon(ctx["factory"])


async def assessment_expire_attempts(ctx: dict[str, Any]) -> int:
    return await expire_attempts(ctx["factory"])


async def inapp_purge(ctx: dict[str, Any]) -> int:
    return await purge_notifications(ctx["factory"])


class WorkerSettings:
    functions = [
        dispatch_outbox,
        dispatch_invitations,
        purge_idempotency,
        coursework_activate_scheduled,
        coursework_remind_due_soon,
        coursework_cleanup_uploads,
        inapp_due_soon,
        inapp_purge,
        assessment_expire_attempts,
        # long-running, never retried automatically (the job records its own failures)
        func(validate_import_package, timeout=1800, max_tries=1, keep_result=3600),
        func(process_moodle_submission, timeout=3600, max_tries=1, keep_result=3600),
        func(run_moodle_submission_import, timeout=5400, max_tries=1, keep_result=3600),
        func(import_course_job, timeout=3600, max_tries=1, keep_result=3600),
        func(run_dataset_setup_item, timeout=5400, max_tries=1, keep_result=3600),
        func(run_dataset_update_run, timeout=5400, max_tries=1, keep_result=3600),
    ]
    cron_jobs = [
        cron(dispatch_outbox, second={0, 10, 20, 30, 40, 50}, run_at_startup=True),
        cron(dispatch_invitations, second={5, 15, 25, 35, 45, 55}, run_at_startup=True),
        cron(purge_idempotency, minute=17, second=0),
        cron(coursework_activate_scheduled, second=30, run_at_startup=True),
        cron(coursework_remind_due_soon, minute={7, 22, 37, 52}, second=0),
        cron(coursework_cleanup_uploads, minute=41, second=0),
        cron(inapp_due_soon, minute={9, 24, 39, 54}, second=0),
        cron(inapp_purge, hour=3, minute=23, second=0),
        cron(assessment_expire_attempts, second={3, 33}, run_at_startup=True),
    ]
    on_startup = on_startup
    on_shutdown = on_shutdown
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_jobs = 4
    job_timeout = 120

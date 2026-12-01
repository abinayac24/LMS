"""ARQ job: validate and extract an uploaded import package (Phase 2 step 2).

Identity rules (nothing is taken from the package or the job payload except two opaque ids):

* the payload carries ``tenant_id`` and ``import_id``, enqueued by server code from the
  authenticated request. The tenant is bound with ``bind_tenant`` BEFORE anything is read, so a
  forged tenant id simply finds no row (forced RLS);
* the importing user is the package owner stored on the ``content_imports`` row (``created_by``),
  never a value from the payload or from inside the ZIP;
* ``JobAuthorization.start`` re-checks tenant, membership, account state and ``course.create`` at
  the start of the job; ``run_validation`` calls ``job.revalidate()`` before every chunk.

The worker's Redis client does not use the API's key encoding (the API client decodes responses),
so the permission cache is NOT used here (``redis=None``): the database is the source of truth for
every job check.
"""

import uuid
from typing import Any

from sqlalchemy import select

from app.authz.permissions import P
from app.core.config import Settings
from app.core.errors import ForbiddenError, TenantError
from app.core.logging import get_logger
from app.core.storage import get_storage
from app.db.tenant_context import bind_tenant
from app.modules.audit.bulk import BulkAuditCollector
from app.modules.audit.service import RequestMeta
from app.modules.lms.models import ContentImport
from app.modules.lms.services.import_course import fail_import, run_import
from app.modules.lms.services.import_validation import fail_package, run_validation
from app.modules.lms.services.job_context import JobAuthorization
from app.modules.lms.services.zip_reader import ZipLimits

logger = get_logger(__name__)

SKIPPED_TENANT_INACTIVE = "tenant_inactive"


async def validate_package(
    factory: Any, settings: Settings, tenant_id: uuid.UUID, import_id: uuid.UUID
) -> str:
    """Returns a short outcome string for the job result (``ready``, ``failed``, ``skipped``...)."""
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        owner = await session.scalar(
            select(ContentImport.created_by).where(ContentImport.id == import_id)
        )
        await session.rollback()
    if owner is None:
        return "not_found"

    async with factory() as session:
        try:
            job = await JobAuthorization.start(
                session,
                settings,
                tenant_id=tenant_id,
                user_id=owner,
                permissions=[P.COURSE_CREATE],
                redis=None,
                meta=RequestMeta(correlation_id=f"import:{import_id}"),
            )
        except TenantError:
            # A suspended institution: leave the package untouched so it can run after reactivation.
            return SKIPPED_TENANT_INACTIVE
        except ForbiddenError:
            # The owner lost access (deactivated, permission removed): record it, do nothing else.
            await bind_tenant(session, tenant_id)
            await fail_package(
                None,
                session,
                owner,
                import_id,
                "AUTHORIZATION_LOST",
                "The importing user or institution is no longer allowed to import.",
            )
            return "failed"
        row = await run_validation(
            job, get_storage(settings), import_id, ZipLimits.from_settings(settings)
        )
        if row is not None:
            return row.status
        # nothing to do (duplicate job, claimed elsewhere, already finished) or failed inside
        status = await session.scalar(
            select(ContentImport.status).where(ContentImport.id == import_id)
        )
        await session.rollback()
        return str(status or "not_found")


async def import_course_package(
    factory: Any, settings: Settings, tenant_id: uuid.UUID, import_id: uuid.UUID
) -> str:
    """Import a validated (``ready``) package as a draft course. Same identity rules as
    ``validate_package``; additionally needs ``course.content.manage`` (the services it calls check
    it against the new course) and carries a ``BulkAuditCollector`` so the import writes ONE
    summary audit row."""
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        owner = await session.scalar(
            select(ContentImport.created_by).where(ContentImport.id == import_id)
        )
        await session.rollback()
    if owner is None:
        return "not_found"

    storage = get_storage(settings)
    async with factory() as session:
        try:
            job = await JobAuthorization.start(
                session,
                settings,
                tenant_id=tenant_id,
                user_id=owner,
                permissions=[P.COURSE_CREATE, P.COURSE_CONTENT_MANAGE],
                redis=None,
                meta=RequestMeta(correlation_id=f"import-course:{import_id}"),
                audit_collector=BulkAuditCollector(import_id),
            )
        except TenantError:
            return SKIPPED_TENANT_INACTIVE  # package stays ready; it can run after reactivation
        except ForbiddenError:
            await bind_tenant(session, tenant_id)
            await fail_import(
                None,
                session,
                storage,
                owner,
                import_id,
                "IMPORT_AUTHORIZATION_LOST",
                "The importing user or institution is no longer allowed to import.",
            )
            return "failed"
        row = await run_import(job, storage, settings, import_id, ZipLimits.from_settings(settings))
        if row is not None:
            return row.status
        status = await session.scalar(
            select(ContentImport.status).where(ContentImport.id == import_id)
        )
        await session.rollback()
        return str(status or "not_found")

"""ARQ job: import ONE platform-approved Moodle submission as a DRAFT course of its own institution.

No import logic lives here. The job re-checks every condition independently of the request that queued it, then hands
the package copy (an ordinary ``content_imports`` row made by the request) to the EXISTING import steps through
``workers.dataset_setup._drive`` (validate -> import as draft), exactly like Dataset Setup does:

1. tenant bound first (a forged id finds no row under forced RLS) and ownership of the row re-read;
2. governance: the trusted store must STILL hold an approval bound to this exact package SHA-256 and review record, a
   registration of this very submission and a clean server scan (a revocation between request and job stops here);
3. integrity: the stored package is re-hashed and must equal the recorded SHA-256, then re-validated with the
   catalogue's own package validator;
4. malware: the package is scanned again, now (fail closed: only ``clean`` continues).

Only then the existing steps run. The result is always a draft course; nothing publishes. Safe to run twice: only a
row in ``importing`` is processed, a finished one is skipped.
"""

import asyncio
import hashlib
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.logging import get_logger
from app.core.storage import get_storage
from app.db.tenant_context import bind_tenant
from app.modules.lms.moodle_models import MoodleSubmission
from app.modules.lms.services import dataset_trust as trust_store
from app.modules.lms.services import malware_scanner
from app.modules.lms.services import moodle_review as rules
from app.modules.lms.services.moodle_submissions import _materialize
from app.modules.lms.services.zip_reader import ZipLimits
from app.workers.dataset_setup import _drive, _read_package
from app.workers.imports import SKIPPED_TENANT_INACTIVE

logger = get_logger(__name__)
MAX_MESSAGE_CHARS = 500


async def _finish(
    factory: Any,
    tenant_id: uuid.UUID,
    submission_id: uuid.UUID,
    *,
    course: str | None,
    code: str | None,
    message: str | None,
) -> None:
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        row = await session.get(MoodleSubmission, submission_id, with_for_update=True)
        if row is None or row.status == "imported":
            await session.rollback()
            return
        if course is not None:
            row.status = "imported"
            row.course_id = uuid.UUID(course)
            row.import_error_code = None
            row.import_error_message = None
        else:
            row.status = "import_failed"
            row.import_error_code = code or "IMPORT_FAILED"
            row.import_error_message = (message or "The import failed.")[:MAX_MESSAGE_CHARS]
        await session.commit()


async def _recheck(settings: Settings, row: MoodleSubmission) -> tuple[str, str] | None:
    """Governance, integrity and malware re-check. Returns ``(code, message)`` to refuse, or None to continue."""
    problems = rules.import_problems(await trust_store.load(settings), row)
    if problems:
        return "GOVERNANCE_BLOCKED", "The platform no longer approves this package: " + problems[0][
            1
        ]
    if not row.package_storage_key or not row.package_size_bytes or not row.package_sha256:
        return "PACKAGE_NOT_FOUND", "The converted package is missing."
    from app.modules.lms.services.dataset_catalog import (
        _check_package,  # the single package validator
    )

    work = Path(await asyncio.to_thread(tempfile.mkdtemp, prefix="mbz-import-"))
    try:
        package = work / "package.zip"
        await _materialize(
            get_storage(settings), row.package_storage_key, int(row.package_size_bytes), package
        )
        digest = await asyncio.to_thread(lambda: hashlib.sha256(package.read_bytes()).hexdigest())
        if digest != row.package_sha256:
            return (
                "PACKAGE_HASH_MISMATCH",
                "The stored package no longer matches the approved file.",
            )
        checked = await _check_package(
            package, package.stat().st_size, ZipLimits.from_settings(settings)
        )
        if checked.unreadable or checked.issues or checked.manifest is None:
            return "PACKAGE_INVALID", "The package no longer passes validation."
        scan = await malware_scanner.scan_package(package, settings)
        if not scan.clean:
            return (
                f"SCAN_{scan.status.upper()}",
                "The malware re-scan did not pass; nothing was imported.",
            )
    finally:
        await asyncio.to_thread(shutil.rmtree, work, True)
    return None


async def process_import(
    factory: Any, settings: Settings, tenant_id: uuid.UUID, submission_id: uuid.UUID
) -> str:
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        row = await session.get(MoodleSubmission, submission_id, with_for_update=True)
        if row is None:
            await session.rollback()
            return "not_found"
        if row.status != "importing" or row.import_id is None or row.tenant_id != tenant_id:
            await session.rollback()
            return "skipped"
        import_id = row.import_id
        refusal = await _recheck(settings, row)
        await session.rollback()
    if refusal is not None:
        await _finish(
            factory, tenant_id, submission_id, course=None, code=refusal[0], message=refusal[1]
        )
        return "failed"
    try:
        outcome = await _drive(factory, settings, tenant_id, import_id)
        state = await _read_package(factory, tenant_id, import_id)
    except Exception:  # noqa: BLE001 - recorded on the submission; the original error goes to the log
        logger.exception("moodle_import_failed", submission_id=str(submission_id))
        await _finish(
            factory,
            tenant_id,
            submission_id,
            course=None,
            code="IMPORT_JOB_ERROR",
            message="The import stopped unexpectedly. Retry to continue.",
        )
        return "failed"
    if state is not None and state[0] == "completed" and isinstance(state[7], str):
        await _finish(factory, tenant_id, submission_id, course=state[7], code=None, message=None)
        return "imported"
    if outcome == SKIPPED_TENANT_INACTIVE:
        await _finish(
            factory,
            tenant_id,
            submission_id,
            course=None,
            code="TENANT_INACTIVE",
            message="This institution is suspended, so the import did not run. Retry after reactivation.",
        )
        return "failed"
    if state is not None and state[0] != "failed":
        return "running"  # still advancing elsewhere: the submission stays 'importing'
    await _finish(
        factory,
        tenant_id,
        submission_id,
        course=None,
        code=(state[1] if state else None) or "PACKAGE_NOT_FOUND",
        message=(state[2] if state else None) or "The package is missing.",
    )
    return "failed"

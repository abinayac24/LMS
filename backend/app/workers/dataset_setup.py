"""ARQ job: process ONE default dataset of one institution (Dataset Setup).

The job adds no import logic. It only drives the package row that ``dataset_setup`` created through
the existing steps, in order, by calling the existing worker functions:

    uploaded -> ``validate_package`` -> ready -> ``import_course_package`` -> completed

and records the outcome on the ``dataset_setup_items`` row. Identity rules are those of the import
jobs (see ``app.workers.imports``): the payload carries only two opaque ids enqueued by server
code; the tenant is bound with ``bind_tenant`` before anything is read, so a forged id finds
nothing (forced RLS); the acting user is the package owner stored on ``content_imports`` and its
permissions are re-checked by the wrapped jobs. Safe to run twice: a finished package is never
touched again, and the item's unique key makes a second copy of a dataset impossible.
"""

import uuid
from typing import Any

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.tenant_context import bind_tenant
from app.modules.lms.dataset_models import DatasetSetupItem, DatasetSetupRun
from app.modules.lms.models import ContentImport
from app.modules.lms.services import dataset_runs as runs
from app.modules.lms.services import dataset_trust as trust_store
from app.modules.lms.services import import_course as importing
from app.modules.lms.services import import_validation as validation
from app.workers.imports import (
    SKIPPED_TENANT_INACTIVE,
    import_course_package,
    validate_package,
)

logger = get_logger(__name__)

MAX_STEPS = 4
MAX_MESSAGE_CHARS = 500


async def _read_package(
    factory: Any, tenant_id: uuid.UUID, import_id: uuid.UUID
) -> tuple[Any, ...] | None:
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        row = await session.get(ContentImport, import_id)
        if row is None:
            await session.rollback()
            return None
        state = (
            row.status,
            row.error_code,
            row.error_message,
            validation.can_start(row),
            importing.can_start_import(row),
            importing.can_retry_import(row),
            row.size_bytes is not None and row.sha256 is not None,
            (row.report or {}).get(importing.IMPORT_KEY, {}).get("courseId")
            if isinstance(row.report, dict)
            else None,
        )
        await session.rollback()
        return state


async def _reset(factory: Any, tenant_id: uuid.UUID, import_id: uuid.UUID, to: str) -> None:
    """Same reset the manual retry endpoints perform, for a failed package that may run again."""
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        row = await session.get(ContentImport, import_id, with_for_update=True)
        if row is None or row.status != "failed":
            await session.rollback()
            return
        row.status = to
        row.error_code = None
        row.error_message = None
        row.report = None if to == "uploaded" else importing.with_import(row, status="retrying")
        row.updated_by = row.created_by
        row.version += 1
        await session.commit()


async def _drive(
    factory: Any, settings: Settings, tenant_id: uuid.UUID, import_id: uuid.UUID
) -> str:
    """Advance the package as far as it can go. Returns the last observed package status."""
    last = ""
    resets = 0  # a package is reset (failed -> runnable) at most ONCE per job
    ran = False  # a validate/import step already ran in THIS job
    for _ in range(MAX_STEPS):
        state = await _read_package(factory, tenant_id, import_id)
        if state is None:
            return "not_found"
        raw_status, error_code, _msg, can_validate, can_import, can_retry_import, uploaded, _c = (
            state
        )
        status = str(raw_status)
        if status == "completed":
            return status
        if status == "failed":
            # The user's retry request authorises ONE new attempt, and only a package that was
            # ALREADY failed when this job started may be reset. A step that fails inside this job
            # (for example COURSE_CODE_EXISTS) stays failed: no second import, no repeated failure
            # audit rows. The next retry is a new job.
            if resets >= 1 or ran:
                return status
            if can_retry_import:
                await _reset(factory, tenant_id, import_id, "ready")
            elif error_code in validation.TRANSIENT_CODES and uploaded:
                await _reset(factory, tenant_id, import_id, "uploaded")
            else:
                return status
            resets += 1
            continue
        if status == "uploaded" or (status == "validating" and can_validate):
            result = await validate_package(factory, settings, tenant_id, import_id)
        elif status == "ready" or (status == "importing" and can_import):
            result = await import_course_package(factory, settings, tenant_id, import_id)
        else:
            return status  # running elsewhere (not stale) or in a state this job does not drive
        ran = True
        if result == SKIPPED_TENANT_INACTIVE:
            return result
        if result == last == status:
            return status  # no progress: do not spin
        last = result
    state = await _read_package(factory, tenant_id, import_id)
    return str(state[0]) if state else "not_found"


async def _record(
    factory: Any, tenant_id: uuid.UUID, item_id: uuid.UUID, import_id: uuid.UUID, outcome: str
) -> None:
    state = await _read_package(factory, tenant_id, import_id)
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        item = await session.get(DatasetSetupItem, item_id, with_for_update=True)
        if item is None:
            await session.rollback()
            return
        if state is not None and state[0] == "completed":
            course = state[7]
            item.status = "completed"
            item.error_code = None
            item.error_message = None
            try:
                item.course_id = uuid.UUID(course) if isinstance(course, str) else None
            except ValueError:
                item.course_id = None
        elif outcome == SKIPPED_TENANT_INACTIVE:
            # Suspended: nothing was processed and nothing runs by itself later. Say so (instead of
            # an endless "processing"); the admin retries after reactivation and the same package
            # is reused.
            item.status = "failed"
            item.error_code = "TENANT_INACTIVE"
            item.error_message = (
                "This institution is suspended, so processing did not run. "
                "Retry after it is reactivated."
            )
        elif state is None or state[0] == "failed":
            item.status = "failed"
            item.error_code = (state[1] if state else None) or "PACKAGE_NOT_FOUND"
            item.error_message = ((state[2] if state else None) or "The package is missing.")[
                :MAX_MESSAGE_CHARS
            ]
        # any other status: still running somewhere; the item stays 'processing' (stall check)
        await runs.finish_item_run(session, item)  # same transaction as the item update
        await session.commit()


GOVERNANCE_MESSAGE = (
    "The platform no longer approves this package for import (review revoked, changed or not "
    "approved). Nothing was imported; ask the platform administrator."
)


async def _governance_blocked(settings: Settings, key: str, sha256: str) -> bool:
    """Last-moment, independent re-check (revocation between queueing and processing). It reads only the
    trusted store, not the dataset folder (the worker does not mount it), so it works wherever the worker
    runs: a key registered as external may be imported only while its NEWEST decision is an approval of
    exactly this package. If the store cannot be read nothing is imported."""
    return not trust_store.import_allowed(await trust_store.load(settings), key, sha256)


async def _fail_item(factory: Any, tenant_id: uuid.UUID, item_id: uuid.UUID) -> None:
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        item = await session.get(DatasetSetupItem, item_id, with_for_update=True)
        if item is not None and item.status != "completed":
            item.status = "failed"
            item.error_code = "DATASET_JOB_ERROR"
            item.error_message = "Processing stopped unexpectedly. Retry to continue."
            await runs.finish_item_run(session, item)
        await session.commit()


async def process_item(
    factory: Any, settings: Settings, tenant_id: uuid.UUID, item_id: uuid.UUID
) -> str:
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        item = await session.get(DatasetSetupItem, item_id, with_for_update=True)
        if item is None or item.status not in ("pending", "processing"):
            await session.rollback()
            return "skipped"
        import_id = item.import_id
        dataset_key = item.dataset_key
        if import_id is not None and await _governance_blocked(
            settings, dataset_key, item.package_sha256
        ):
            item.status = "failed"
            item.error_code = "GOVERNANCE_BLOCKED"
            item.error_message = GOVERNANCE_MESSAGE
            await runs.finish_item_run(session, item)
            await session.commit()
            return "failed"
        if import_id is None:
            item.status = "failed"
            item.error_code = "PACKAGE_NOT_FOUND"
            item.error_message = "The dataset package was not prepared."
            await runs.finish_item_run(session, item)
            await session.commit()
            return "failed"
        item.status = "processing"
        await runs.start_item_run(session, item)
        await session.commit()
    try:
        outcome = await _drive(factory, settings, tenant_id, import_id)
        await _record(factory, tenant_id, item_id, import_id, outcome)
    except Exception:  # noqa: BLE001 - recorded on the item; the original error goes to the log
        logger.exception("dataset_setup_item_failed", item_id=str(item_id))
        await _fail_item(factory, tenant_id, item_id)
        return "failed"
    return outcome


async def process_run(
    factory: Any, settings: Settings, tenant_id: uuid.UUID, run_id: uuid.UUID
) -> str:
    """Drive ONE ``update_copy`` run: the newer package, imported as a separate draft course.

    Same steps as ``process_item`` (validate, import) on the run's OWN package row; the item and
    its original course are never read or written. The importer takes the course code the run
    chose (``course_code_override``). Safe to run twice: a finished run is skipped."""
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        run = await session.get(DatasetSetupRun, run_id, with_for_update=True)
        if (
            run is None
            or run.run_kind != "update_copy"
            or run.status not in ("queued", "processing")
        ):
            await session.rollback()
            return "skipped"
        import_id = run.import_id
        if import_id is not None and await _governance_blocked(
            settings, run.dataset_key, run.package_sha256
        ):
            run.status = "failed"
            run.error_code = "GOVERNANCE_BLOCKED"
            run.error_message = GOVERNANCE_MESSAGE
            run.finished_at = runs.now()
            await session.commit()
            return "failed"
        if import_id is None:
            run.status = "failed"
            run.error_code = "PACKAGE_NOT_FOUND"
            run.error_message = "The dataset package was not prepared."
            run.finished_at = runs.now()
            await session.commit()
            return "failed"
        run.status = "processing"
        if run.started_at is None:
            run.started_at = runs.now()
        await session.commit()
    try:
        outcome = await _drive(factory, settings, tenant_id, import_id)
        state = await _read_package(factory, tenant_id, import_id)
    except Exception:  # noqa: BLE001 - recorded on the run; the original error goes to the log
        logger.exception("dataset_update_run_failed", run_id=str(run_id))
        state, outcome = None, "failed"
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            run = await session.get(DatasetSetupRun, run_id, with_for_update=True)
            if run is not None and run.status not in ("completed", "failed"):
                run.status = "failed"
                run.error_code = "DATASET_JOB_ERROR"
                run.error_message = "Processing stopped unexpectedly. Start the update again."
                run.finished_at = runs.now()
            await session.commit()
        return "failed"
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        run = await session.get(DatasetSetupRun, run_id, with_for_update=True)
        if run is None:
            await session.rollback()
            return outcome
        if state is not None and state[0] == "completed":
            run.status = "completed"
            run.error_code = None
            run.error_message = None
            try:
                run.course_id = uuid.UUID(state[7]) if isinstance(state[7], str) else None
            except ValueError:
                run.course_id = None
            run.finished_at = runs.now()
        elif outcome == SKIPPED_TENANT_INACTIVE:
            run.status = "failed"
            run.error_code = "TENANT_INACTIVE"
            run.error_message = "This institution is suspended, so processing did not run."
            run.finished_at = runs.now()
        elif state is None or state[0] == "failed":
            run.status = "failed"
            run.error_code = (state[1] if state else None) or "PACKAGE_NOT_FOUND"
            run.error_message = ((state[2] if state else None) or "The package is missing.")[
                :MAX_MESSAGE_CHARS
            ]
            run.finished_at = runs.now()
        await session.commit()
    return outcome

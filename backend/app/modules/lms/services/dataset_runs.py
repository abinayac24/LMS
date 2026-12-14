"""Per-attempt history of Dataset Setup (table ``dataset_setup_runs``, migration 0021).

Every function is safe while 0021 is not applied: ``runs_ready`` is checked first and, without the
table, history is simply not recorded (the item row keeps working exactly as before). Callers pass
a tenant-bound session, so forced RLS scopes every statement; nothing here takes a tenant id.

Rows are appended (one per attempt) and updated as the attempt progresses; they are never deleted.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.lms.dataset_models import DatasetSetupItem, DatasetSetupRun

MAIN_KINDS = ("import", "retry")  # share the item's own attempt counter
MAX_MESSAGE_CHARS = 500


async def runs_ready(db: AsyncSession) -> bool:
    return bool(
        (
            await db.execute(text("SELECT to_regclass('public.dataset_setup_runs') IS NOT NULL"))
        ).scalar_one()
    )


def now() -> datetime:
    return datetime.now(UTC)


def close_stalled(run: DatasetSetupRun) -> None:
    """Close an unfinished run that never reported back (job lost). Finished runs are untouched."""
    if run.status not in ("queued", "processing"):
        return
    run.status = "failed"  # the status check has no 'stalled' value: the code says why
    run.error_code = "PROCESSING_STALLED"
    run.error_message = "Processing stopped before it finished."
    run.finished_at = now()


async def completed_copies(db: AsyncSession) -> set[tuple[uuid.UUID, str]]:
    """``(item id, package sha256)`` of every update copy that finished: that version is no longer
    an 'available update' for the institution. Empty while the table is absent."""
    if not await runs_ready(db):
        return set()
    rows = await db.execute(
        select(DatasetSetupRun.item_id, DatasetSetupRun.package_sha256).where(
            DatasetSetupRun.run_kind == "update_copy", DatasetSetupRun.status == "completed"
        )
    )
    return {(r[0], r[1]) for r in rows.all()}


async def add_item_run(
    db: AsyncSession,
    item: DatasetSetupItem,
    *,
    retry: bool,
    user_id: uuid.UUID,
    version: str | None,
    size_bytes: int | None,
) -> DatasetSetupRun | None:
    """A new ``queued`` run for the attempt the item just entered (``item.attempts``)."""
    if not await runs_ready(db):
        return None
    run = DatasetSetupRun(
        tenant_id=item.tenant_id,
        item_id=item.id,
        domain=item.domain,
        dataset_key=item.dataset_key,
        attempt=item.attempts,
        run_kind="retry" if retry or item.attempts > 1 else "import",
        dataset_version=version,
        package_sha256=item.package_sha256,
        package_size_bytes=size_bytes,
        import_id=item.import_id,
        status="queued",
        requested_by=user_id,
        queued_at=now(),
    )
    # an earlier attempt that never reported back (job lost) is closed, not left "queued" forever
    for old in (
        await db.execute(
            select(DatasetSetupRun).where(
                DatasetSetupRun.item_id == item.id,
                DatasetSetupRun.run_kind.in_(MAIN_KINDS),
                DatasetSetupRun.status.in_(("queued", "processing")),
            )
        )
    ).scalars():
        close_stalled(old)
    db.add(run)
    await db.flush()
    return run


async def _item_run(db: AsyncSession, item: DatasetSetupItem) -> DatasetSetupRun | None:
    return (
        await db.execute(
            select(DatasetSetupRun)
            .where(
                DatasetSetupRun.item_id == item.id,
                DatasetSetupRun.attempt == item.attempts,
                DatasetSetupRun.run_kind.in_(MAIN_KINDS),
            )
            .with_for_update()
        )
    ).scalar_one_or_none()


async def start_item_run(db: AsyncSession, item: DatasetSetupItem) -> None:
    """The worker picked the item up."""
    if not await runs_ready(db):
        return
    run = await _item_run(db, item)
    if run is not None and run.status in ("queued", "processing"):
        run.status = "processing"
        run.import_id = item.import_id
        if run.started_at is None:
            run.started_at = now()


async def finish_item_run(db: AsyncSession, item: DatasetSetupItem) -> None:
    """Copy the item's final outcome (completed / failed) onto the attempt's run."""
    if item.status not in ("completed", "failed") or not await runs_ready(db):
        return
    run = await _item_run(db, item)
    if run is None or run.status in ("completed", "failed"):
        return
    run.status = item.status
    run.import_id = item.import_id
    run.course_id = item.course_id
    run.error_code = item.error_code
    run.error_message = (item.error_message or "")[:MAX_MESSAGE_CHARS] or None
    run.finished_at = now()


async def code_override_for_import(db: AsyncSession, import_id: uuid.UUID) -> str | None:
    """The course code an ``update_copy`` run chose for this package (None for every other
    import). Used by the importer so a newer version never collides with the original course."""
    if not await runs_ready(db):
        return None
    return (
        await db.execute(
            select(DatasetSetupRun.course_code_override)
            .where(
                DatasetSetupRun.import_id == import_id,
                DatasetSetupRun.run_kind == "update_copy",
                DatasetSetupRun.course_code_override.is_not(None),
            )
            .order_by(DatasetSetupRun.queued_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def list_runs(db: AsyncSession, *, limit: int = 100) -> list[DatasetSetupRun]:
    if not await runs_ready(db):
        return []
    return list(
        (
            await db.execute(
                select(DatasetSetupRun)
                .execution_options(populate_existing=True)
                .order_by(DatasetSetupRun.queued_at.desc(), DatasetSetupRun.attempt.desc())
                .limit(limit)
            )
        ).scalars()
    )


def run_out(run: DatasetSetupRun, *, stalled: bool = False) -> dict[str, Any]:
    return {
        "id": run.id,
        "itemId": run.item_id,
        "key": run.dataset_key,
        "attempt": run.attempt,
        "kind": run.run_kind,
        "datasetVersion": run.dataset_version,
        "packageSha256": run.package_sha256,
        "packageSizeBytes": run.package_size_bytes,
        "importId": run.import_id,
        "courseId": run.course_id,
        "courseCodeOverride": run.course_code_override,
        "status": "failed" if stalled else run.status,
        "errorCode": "PROCESSING_STALLED" if stalled else run.error_code,
        "errorMessage": run.error_message,
        "requestedBy": run.requested_by,
        "queuedAt": run.queued_at,
        "startedAt": run.started_at,
        "finishedAt": run.finished_at,
    }

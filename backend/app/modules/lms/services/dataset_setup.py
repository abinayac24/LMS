"""Dataset Setup service: an institution's dataset choice and its default-dataset processing.

Nothing here imports content by itself. Default packages travel through the SAME pipeline as a
manual upload (``import_packages`` storage lifecycle, then the ``validate_import_package`` and
``import_course_job`` worker logic), only the ZIP's origin differs: the platform's verified default
file is copied into THIS institution's package storage as an ordinary ``content_imports`` row owned
by the administrator who started the processing. Rules:

* saving the choice never starts anything; processing starts only on an explicit request;
* ``dataset_setup_items`` is unique per (institution, domain, dataset), so repeated or concurrent
  "start"/"retry" requests can never create a second copy of a default dataset; a completed item is
  never touched again, a failed one restarts from the package state it reached;
* every read and write is tenant-bound by RLS; nothing from a package or a request names a tenant;
* functions flush but never commit (the router owns the transaction), like the other LMS services.
"""

import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.authz.context import AuthContext
from app.core.config import Settings
from app.core.errors import BusinessRuleError, ConflictError, ServiceUnavailableError
from app.core.logging import get_logger
from app.core.storage import ObjectStorage
from app.modules.crud.toolkit import audit
from app.modules.lms.dataset_models import DatasetSetup, DatasetSetupItem, DatasetSetupRun
from app.modules.lms.models import ContentImport, Course
from app.modules.lms.services import dataset_catalog as catalog
from app.modules.lms.services import dataset_runs as runs
from app.modules.lms.services import dataset_selection as selection
from app.modules.lms.services import dataset_trust as trust_store
from app.modules.lms.services import import_course as importing
from app.modules.lms.services import import_packages as packages
from app.modules.lms.services import import_validation as validation
from app.modules.lms.services.zip_reader import ZipLimits

logger = get_logger(__name__)

CHOICES = ("default", "manual", "both")
WITH_DEFAULT = ("default", "both")
WITH_MANUAL = ("manual", "both")
STALE_AFTER = timedelta(minutes=45)  # queued/processing without progress: the job is gone
_ACTIVE = ("pending", "processing")


def _run_stalled(run: DatasetSetupRun) -> bool:
    return (
        run.status in ("queued", "processing") and datetime.now(UTC) - run.updated_at > STALE_AFTER
    )


def _is_stalled(item: DatasetSetupItem) -> bool:
    return item.status in _ACTIVE and datetime.now(UTC) - item.updated_at > STALE_AFTER


async def get_setup(ctx: AuthContext, *, lock: bool = False) -> DatasetSetup | None:
    stmt = select(DatasetSetup)
    if lock:
        stmt = stmt.with_for_update()
    return (await ctx.db.execute(stmt)).scalar_one_or_none()


async def save_config(
    ctx: AuthContext, courses_mode: str, coding_mode: str, version: int | None
) -> DatasetSetup:
    """Create or update the institution's choice. Imports nothing."""
    for mode in (courses_mode, coding_mode):
        if mode not in CHOICES:
            raise BusinessRuleError(
                "Choose Default Dataset, Manual Upload or Both.", code="INVALID_DATASET_MODE"
            )
    row = await get_setup(ctx, lock=True)
    if row is None:
        row = DatasetSetup(
            tenant_id=ctx.tenant_id,
            courses_mode=courses_mode,
            coding_mode=coding_mode,
            created_by=ctx.user_id,
            updated_by=ctx.user_id,
        )
        try:
            async with ctx.db.begin_nested():
                ctx.db.add(row)
                await ctx.db.flush()
        except IntegrityError:  # two first saves at once: the other one won
            raise ConflictError(
                "The dataset configuration was just saved by someone else. Reload and retry.",
                code="STALE_VERSION",
            ) from None
        before: dict[str, Any] | None = None
    else:
        if version is not None and version != row.version:
            raise ConflictError(
                "The dataset configuration was changed by someone else. Reload and retry.",
                code="STALE_VERSION",
            )
        before = {"coursesMode": row.courses_mode, "codingMode": row.coding_mode}
        if (row.courses_mode, row.coding_mode) != (courses_mode, coding_mode):
            row.courses_mode = courses_mode
            row.coding_mode = coding_mode
            row.updated_by = ctx.user_id
            row.version += 1
            await ctx.db.flush()
    await audit(
        ctx,
        "lms.dataset_setup.configured",
        "dataset_setup",
        row.id,
        {"coursesMode": courses_mode, "codingMode": coding_mode},
        before_state=before,
        after_state={"coursesMode": courses_mode, "codingMode": coding_mode},
    )
    return row


async def _fresh_package(
    ctx: AuthContext, storage: ObjectStorage, settings: Settings, dataset: catalog.DefaultDataset
) -> ContentImport:
    """Copy the default ZIP into this institution's package storage (status ``uploaded``).

    The file is streamed (never held in memory). Storage hashes the bytes while writing them; if that
    digest is not the recorded one the copy is removed and the request fails (the router rolls the
    transaction back), so a damaged default file can never become a package."""
    row = await packages.begin_package(ctx, storage, dataset.filename)
    stored = await packages.store_package(
        ctx,
        storage,
        row.id,
        catalog.iter_file(dataset),
        max_bytes=int(settings.import_max_package_mb) * 1024 * 1024,
    )
    if stored.sha256 != dataset.sha256:
        await storage.delete(stored.storage_key)
        raise BusinessRuleError(
            "The default dataset file does not match its recorded checksum.",
            code="DEFAULT_DATASET_CORRUPT",
        )
    return stored


def _reusable(row: ContentImport | None, user_id: uuid.UUID) -> bool:
    """Whether the item's existing package can simply be processed again."""
    if row is None or row.status in ("deleted", "uploading") or row.created_by != user_id:
        return False
    if row.status != "failed":
        return True
    if isinstance(row.report, dict) and importing.IMPORT_KEY in row.report:
        return importing.can_retry_import(row)
    return row.error_code in validation.TRANSIENT_CODES and row.size_bytes is not None


async def _blocked_failed_items(
    ctx: AuthContext, settings: Settings, importable: set[str]
) -> list[dict[str, Any]]:
    """Failed or stalled course items whose package is not import-ready now (never retried)."""
    rows = (
        await ctx.db.execute(
            select(DatasetSetupItem).where(DatasetSetupItem.domain == catalog.COURSES)
        )
    ).scalars()
    trust = await trust_store.load(settings)
    entries = {e.key for e in await catalog.alist_catalog(settings, catalog.COURSES)}
    out: list[dict[str, Any]] = []
    for item in rows:
        if not (item.status == "failed" or _is_stalled(item)) or item.dataset_key in importable:
            continue
        state = _retry_state(item, _is_stalled(item), False, item.dataset_key in entries, trust)
        out.append({"key": item.dataset_key, "reason": state["retryBlockedReason"]})
    return out


async def schedule_default_courses(
    ctx: AuthContext,
    storage: ObjectStorage,
    settings: Settings,
    *,
    only_failed: bool,
    keys: list[str] | None = None,
) -> list[tuple[uuid.UUID, int]]:
    """Make the chosen default course datasets ready to process; returns ``(item_id, attempt)``
    pairs the router queues AFTER it commits. Completed or currently running items are skipped.

    ``keys`` selects any combination of catalogue datasets (one or several, plain or COMBINED);
    ``None`` keeps the original behaviour (every import-ready dataset). A combined key stands for
    its components and any ``dependencies`` are added (``dataset_selection``): each resulting plain
    dataset is ONE item per institution, so a component that is shared, selected twice or already
    imported is never installed twice. A key that is not import-ready is refused as a whole: nothing
    is scheduled for a partly invalid selection."""
    setup = await get_setup(ctx, lock=True)  # serialises concurrent start/retry per institution
    if setup is None or setup.courses_mode not in WITH_DEFAULT:
        raise BusinessRuleError(
            "Save Default Dataset or Both for Courses before processing.",
            code="DEFAULT_NOT_SELECTED",
        )
    datasets = await catalog.alist_default_datasets(settings, catalog.COURSES)
    requested: list[str] = []
    combined_parts: dict[str, tuple[str, ...]] = {}
    if keys is not None:
        wanted = list(dict.fromkeys(keys))  # de-duplicated, order kept
        if not wanted:
            raise BusinessRuleError("Select at least one dataset.", code="NO_DATASET_SELECTED")
        all_entries = {e.key: e for e in await catalog.alist_all(settings)}
        resolved = selection.resolve_selection(all_entries, wanted)
        by_key = {d.key: d for d in datasets}
        # a resolved key without a native package cannot be processed by the shared pipeline
        not_native = [k for k in resolved.order if k not in by_key]
        missing = [*resolved.missing, *resolved.unavailable, *not_native]
        if missing:
            raise BusinessRuleError(
                "These datasets are not available for import: " + ", ".join(missing),
                code="DATASET_NOT_AVAILABLE",
                details=[
                    {"key": k, "problems": list(resolved.unavailable.get(k, ()))} for k in missing
                ],
            )
        datasets = [by_key[k] for k in resolved.order]  # dependencies first
        requested = wanted
        combined_parts = resolved.combined
    else:
        # "everything import-ready": still order dependencies first (same resolver as a selection)
        everything = {e.key: e for e in await catalog.alist_all(settings)}
        order = selection.resolve_selection(everything, [d.key for d in datasets]).order
        by_key = {d.key: d for d in datasets}
        datasets = [by_key[k] for k in order if k in by_key]
    if not datasets:
        raise BusinessRuleError(
            "No default course dataset is available on the server.",
            code="DEFAULT_DATASET_UNAVAILABLE",
        )
    scheduled: list[tuple[uuid.UUID, int]] = []
    versions = {e.key: e.version for e in await catalog.alist_catalog(settings, catalog.COURSES)}
    for dataset in datasets:
        item = (
            await ctx.db.execute(
                select(DatasetSetupItem)
                .where(
                    DatasetSetupItem.domain == dataset.domain,
                    DatasetSetupItem.dataset_key == dataset.key,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if item is None:
            if only_failed:
                continue
            item = DatasetSetupItem(
                tenant_id=ctx.tenant_id,
                domain=dataset.domain,
                dataset_key=dataset.key,
                package_sha256=dataset.sha256,
                status="failed",  # becomes 'pending' below
                attempts=0,
                requested_by=ctx.user_id,
            )
            ctx.db.add(item)
            await ctx.db.flush()
        elif item.status == "completed":
            continue
        elif item.status in _ACTIVE and not _is_stalled(item):
            continue  # already queued or running
        elif only_failed and item.status != "failed" and not _is_stalled(item):
            continue

        current = (
            await ctx.db.get(ContentImport, item.import_id) if item.import_id is not None else None
        )
        if not _reusable(current, ctx.user_id) or item.package_sha256 != dataset.sha256:
            if (
                current is not None
                and current.status not in ("deleted", "uploading")
                and current.created_by == ctx.user_id  # only a package this user may delete
            ):
                try:  # retire the unusable package of a previous attempt (best effort)
                    if importing.has_staging(current):  # same order as the delete endpoint
                        await validation.purge_staging(
                            storage,
                            ctx.tenant_id,
                            current.id,
                            current,
                            ZipLimits.from_settings(settings),
                        )
                    await packages.delete_package(ctx, storage, current.id)
                except Exception:  # noqa: BLE001 - a leftover object must not block the retry
                    logger.warning("dataset_setup_old_package_cleanup_failed")
            fresh = await _fresh_package(ctx, storage, settings, dataset)
            item.import_id = fresh.id
            item.package_sha256 = dataset.sha256
        item.status = "pending"
        item.attempts += 1
        item.error_code = None
        item.error_message = None
        item.course_id = None
        item.requested_by = ctx.user_id
        await ctx.db.flush()
        await runs.add_item_run(
            ctx.db,
            item,
            retry=only_failed,
            user_id=ctx.user_id,
            version=versions.get(dataset.key),
            size_bytes=dataset.size_bytes,
        )
        scheduled.append((item.id, item.attempts))
    if only_failed and keys is None and not scheduled:
        blocked = await _blocked_failed_items(ctx, settings, {d.key for d in datasets})
        if blocked:
            raise BusinessRuleError(
                "Retry is not possible: the platform does not currently approve the package of every failed "
                "import. Nothing was queued. Ask your platform administrator to review the package; Retry "
                "becomes available again once it is approved.",
                code="RETRY_BLOCKED",
                details=blocked,
            )
    if scheduled:
        await audit(
            ctx,
            "lms.dataset_setup.processing_started",
            "dataset_setup",
            setup.id,
            {
                "datasets": len(scheduled),
                "retry": only_failed,
                "keys": [d.key for d in datasets],
                "combined": len(datasets) > 1,
                "requested": requested,
                "combinedDatasets": {k: list(v) for k, v in combined_parts.items()},
            },
        )
    return scheduled


async def preview_selection(
    ctx: AuthContext, settings: Settings, keys: list[str]
) -> dict[str, Any]:
    """What starting an import of ``keys`` WOULD do for this institution. Read-only: no row, file
    or job is created. Each entry says ``will_import`` / ``already_imported`` / ``in_progress`` /
    ``will_retry`` / ``unavailable`` (with the catalogue's reasons).

    A combined dataset is expanded into its components and dependencies are added
    (``dataset_selection``): the rows are the PLAIN datasets that would be processed, each with
    ``via`` (why it is included), and ``selection`` describes each chosen entry with its components."""
    wanted = list(dict.fromkeys(keys))
    entries = {e.key: e for e in await catalog.alist_all(settings)}
    resolved = selection.resolve_selection(entries, wanted)
    items = {
        i.dataset_key: i
        for i in (
            await ctx.db.execute(select(DatasetSetupItem).execution_options(populate_existing=True))
        ).scalars()
    }
    rows: list[dict[str, Any]] = []
    # every missing/unavailable key, including a dependency or component nobody selected by name,
    # so an unusable part always blocks ``canStart`` instead of being silently left out
    unresolved = [
        k for k in dict.fromkeys([*resolved.missing, *resolved.unavailable]) if k not in resolved.order
    ]
    for key in [*resolved.order, *unresolved]:
        via = list(resolved.via.get(key, ("selected",)))
        entry = entries.get(key)
        item = items.get(key)
        ready = bool(entry and entry.import_ready)
        if entry is None:
            action, reason = "unavailable", "This dataset is not in the catalogue."
        elif not ready:
            action = "unavailable"
            reason = (
                "; ".join(catalog.PROBLEM_MESSAGES.get(p, p) for p in entry.problems)
                or "Not import-ready."
            )
        elif item is None:
            action, reason = "will_import", None
        elif item.status == "completed":
            action, reason = "already_imported", "Already imported; it will not be imported again."
        elif item.status in _ACTIVE and not _is_stalled(item):
            action, reason = "in_progress", "Already queued or running."
        else:
            action, reason = "will_retry", item.error_message
        rows.append(
            {
                "key": key,
                "title": entry.title if entry else key,
                "courseCode": entry.course_code if entry else None,
                "version": entry.version if entry else None,
                "sha256": entry.sha256 if entry else None,
                "sizeBytes": entry.size_bytes if entry else None,
                "counts": dict(entry.counts) if entry and entry.counts else None,
                "action": action,
                "reason": reason,
                "via": via,
            }
        )
    action_of = {r["key"]: r["action"] for r in rows}
    chosen: list[dict[str, Any]] = []
    for key in wanted:
        entry = entries.get(key)
        parts = resolved.combined.get(key)
        comp_actions = [action_of.get(k, "unavailable") for k in (parts or (key,))]
        if "unavailable" in comp_actions:
            overall = "unavailable"
        elif "in_progress" in comp_actions:
            overall = "in_progress"
        elif "will_import" in comp_actions:
            overall = "will_import"
        elif "will_retry" in comp_actions:
            overall = "will_retry"
        else:
            overall = "already_imported"
        chosen.append(
            {
                "key": key,
                "title": entry.title if entry else key,
                "kind": entry.kind if entry else "dataset",
                "action": overall,
                "components": [
                    {
                        "key": k,
                        "title": entries[k].title if k in entries else k,
                        "action": action_of.get(k, "unavailable"),
                    }
                    for k in (parts or ())
                ],
            }
        )
    actionable = [r for r in rows if r["action"] in ("will_import", "will_retry")]
    return {
        "datasets": rows,
        "selection": chosen,
        "summary": {
            "selected": len(rows),
            "willImport": sum(r["action"] == "will_import" for r in rows),
            "willRetry": sum(r["action"] == "will_retry" for r in rows),
            "alreadyImported": sum(r["action"] == "already_imported" for r in rows),
            "inProgress": sum(r["action"] == "in_progress" for r in rows),
            "unavailable": sum(r["action"] == "unavailable" for r in rows),
            "lessons": sum((r["counts"] or {}).get("lessons", 0) for r in actionable),
            "modules": sum((r["counts"] or {}).get("modules", 0) for r in actionable),
            "canStart": bool(actionable) and all(r["action"] != "unavailable" for r in rows),
        },
    }


def _overall(setup: DatasetSetup | None, items: list[DatasetSetupItem], available: int) -> str:
    if setup is None:
        return "not_configured"
    if any(i.status in _ACTIVE and not _is_stalled(i) for i in items):
        return "processing"
    if any(i.status == "failed" or _is_stalled(i) for i in items):
        return "failed"
    done = {i.dataset_key for i in items if i.status == "completed"}
    if setup.courses_mode in WITH_DEFAULT and available and len(done) >= available:
        return "completed"
    return "saved"


def _retry_state(
    item: DatasetSetupItem, stalled: bool, importable: bool, in_catalogue: bool, trust: Any
) -> dict[str, Any]:
    """Whether Retry may be offered for this item right now, and if not, why.

    A failed or stalled item is retryable only while the catalogue still offers its package as import-ready
    (approved, scanned, valid). This is a display aid: the server re-checks governance on the retry request
    and again in the worker, whatever this says."""
    if not (stalled or item.status == "failed"):
        return {"retryable": False, "retryBlockedReason": None}
    if importable:
        return {"retryable": True, "retryBlockedReason": None}
    decision = (trust.decisions.get(item.dataset_key) or {}).get("decision")
    if decision in ("revoked", "rejected"):
        reason = "GOVERNANCE_REVOKED"
    elif not in_catalogue:
        reason = "DATASET_MISSING"
    else:
        reason = "NOT_IMPORTABLE"
    return {"retryable": False, "retryBlockedReason": reason}


async def build_state(ctx: AuthContext, settings: Settings) -> dict[str, Any]:
    # populate_existing: rows changed earlier in this request (start/retry) must be re-read, because
    # ``updated_at`` is set by a database trigger and the in-memory copy would still hold the old
    # time (a just-retried item would look stalled).
    setup = (
        await ctx.db.execute(select(DatasetSetup).execution_options(populate_existing=True))
    ).scalar_one_or_none()
    items = list(
        (
            await ctx.db.execute(select(DatasetSetupItem).execution_options(populate_existing=True))
        ).scalars()
    )
    all_entries = await catalog.alist_all(settings)
    entries = [e for e in all_entries if e.domain == catalog.COURSES]
    available = [d for e in entries if (d := e.as_default())]  # import-ready only
    entry_by_key = {e.key: e for e in entries}
    imports: dict[uuid.UUID, ContentImport] = {}
    import_ids = [i.import_id for i in items if i.import_id is not None]
    if import_ids:
        rows = await ctx.db.execute(select(ContentImport).where(ContentImport.id.in_(import_ids)))
        imports = {r.id: r for r in rows.scalars()}
    course_ids = [i.course_id for i in items if i.course_id is not None]
    courses: dict[uuid.UUID, Course] = {}
    if course_ids:
        course_rows = await ctx.db.execute(select(Course).where(Course.id.in_(course_ids)))
        courses = {c.id: c for c in course_rows.scalars()}
    copied = await runs.completed_copies(ctx.db)
    trust = await trust_store.load(settings)
    out_items = []
    importable = {d.key for d in available}
    for item in sorted(items, key=lambda i: i.created_at):
        dataset = entry_by_key.get(item.dataset_key)
        package = imports.get(item.import_id) if item.import_id else None
        course = courses.get(item.course_id) if item.course_id else None
        stalled = _is_stalled(item)
        out_items.append(
            {
                "id": item.id,
                "domain": item.domain,
                "key": item.dataset_key,
                "title": dataset.title if dataset else item.dataset_key,
                "status": "failed" if stalled else item.status,
                "errorCode": "PROCESSING_STALLED" if stalled else item.error_code,
                "errorMessage": (
                    "Processing stopped before it finished. Retry to continue."
                    if stalled
                    else item.error_message
                ),
                "attempts": item.attempts,
                "importId": item.import_id,
                "importStatus": package.status if package else None,
                "courseId": item.course_id if course else None,
                "courseCode": course.code if course else None,
                "courseTitle": course.title if course else None,
                "courseRemoved": bool(item.course_id and course is None),
                "courseStatus": course.status if course else None,
                "updatedAt": item.updated_at,
                "createdAt": item.created_at,
                "packageSha256": item.package_sha256,
                **_retry_state(item, stalled, item.dataset_key in importable, dataset is not None, trust),
                "governanceRevoked": bool(
                    (trust.decisions.get(item.dataset_key) or {}).get("decision")
                    in ("revoked", "rejected")
                    and (trust.decisions.get(item.dataset_key) or {}).get("packageSha256")
                    == item.package_sha256
                ),
                # the catalogue's version, only while it is still the package this institution
                # processed (an older version is not recorded without a schema change)
                "datasetVersion": (
                    dataset.version if dataset and dataset.sha256 == item.package_sha256 else None
                ),
                "updateAvailable": _update_available(
                    item, dataset.sha256 if dataset else None, copied
                ),
            }
        )
    history_ready = await runs.runs_ready(ctx.db)
    run_rows = await runs.list_runs(ctx.db)
    started = {i.dataset_key for i in items}
    item_by_key = {i.dataset_key: i for i in items}
    return {
        "configured": setup is not None,
        "status": _overall(setup, items, len(available)),
        "coursesMode": setup.courses_mode if setup else None,
        "codingMode": setup.coding_mode if setup else None,
        "version": setup.version if setup else None,
        "items": out_items,
        "historyAvailable": history_ready,
        "runs": [runs.run_out(r, stalled=_run_stalled(r)) for r in run_rows],
        "defaults": [
            {
                "key": d.key,
                "domain": d.domain,
                "title": d.title,
                "courseCode": d.course_code,
                "sizeBytes": d.size_bytes,
                "started": d.key in started,
                "version": entry_by_key[d.key].version,
                "subject": entry_by_key[d.key].subject,
                "level": entry_by_key[d.key].level,
                "category": entry_by_key[d.key].category,
                "provider": entry_by_key[d.key].provider,
                "dependencies": list(entry_by_key[d.key].dependencies),
                "updateAvailable": _update_available(item_by_key.get(d.key), d.sha256, copied),
                # only an APPROVED external package is ever here (import-ready); shown so the admin sees the origin
                "source": entry_by_key[d.key].source,
                "governance": entry_by_key[d.key].governance,
            }
            for d in available
        ],
        "combined": _combined_state(
            [e for e in all_entries if e.kind == selection.COMBINED],
            {e.key: e for e in all_entries},
            item_by_key,
            courses,
        ),
        # No coding dataset format or import exists in the platform yet: the choice is stored and
        # reported honestly instead of pretending something was imported.
        "coding": {
            "defaultAvailable": False,
            "manualAvailable": False,
            "message": (
                "Coding content import is not available yet. Your choice is saved and will "
                "apply when the coding module is released."
            ),
        },
    }


def _component_status(item: DatasetSetupItem | None) -> str:
    """One component's state for THIS institution (``not_imported`` when it has no item yet)."""
    if item is None:
        return "not_imported"
    return "failed" if _is_stalled(item) else _STATE.get(item.status, item.status)


def _combined_state(
    combined: list[catalog.CatalogEntry],
    by_key: dict[str, catalog.CatalogEntry],
    items: dict[str, DatasetSetupItem],
    courses: dict[uuid.UUID, Course],
) -> list[dict[str, Any]]:
    """Each combined dataset with this institution's status of every component and the overall one.

    Nothing is stored for a combined dataset itself: its components are ordinary items, so the
    overall status is derived (``dataset_selection.combined_status``) and can never claim more than
    its parts: ``imported`` only when every component is, ``partial`` when some are not (failed or
    not started)."""
    out: list[dict[str, Any]] = []
    for e in sorted(combined, key=lambda x: (x.title.casefold(), x.key)):
        parts = []
        for comp in e.components:
            item = items.get(comp["key"])
            course = courses.get(item.course_id) if item and item.course_id else None
            target = by_key.get(comp["key"])
            parts.append(
                {
                    "key": comp["key"],
                    "title": target.title if target else comp["key"],
                    "version": target.version if target else None,
                    "importReady": bool(target and target.import_ready),
                    "status": _component_status(item),
                    "courseId": item.course_id if item and course else None,
                    "courseCode": course.code if course else None,
                    "courseStatus": course.status if course else None,
                    "errorMessage": item.error_message if item and item.status == "failed" else None,
                }
            )
        out.append(
            {
                "key": e.key,
                "domain": e.domain,
                "title": e.title,
                "description": e.description,
                "version": e.version,
                "category": e.category,
                "subject": e.subject,
                "level": e.level,
                "provider": e.provider,
                "importReady": e.import_ready,
                "problems": [
                    {"code": c, "message": catalog.PROBLEM_MESSAGES.get(c, c)} for c in e.problems
                ],
                "dependencies": list(e.dependencies),
                "status": selection.combined_status([p["status"] for p in parts]),
                "components": parts,
            }
        )
    return out


# --------------------------------------------------------------------- catalogue: this institution
def _update_available(
    item: DatasetSetupItem | None,
    current_sha256: str | None,
    copied: set[tuple[uuid.UUID, str]] | None = None,
) -> bool:
    """The catalogue holds a different package than the one this institution processed, and that
    version was not already imported as a separate copy (``copied``). A later, newer package is a
    different digest, so it is detected again. Informational only: nothing is re-imported
    automatically."""
    if not (item and current_sha256 and item.package_sha256 != current_sha256):
        return False
    return (item.id, current_sha256) not in (copied or set())


_STATE = {
    "pending": "queued",
    "processing": "processing",
    "completed": "imported",
    "failed": "failed",
}


async def institution_states(
    ctx: AuthContext, entries: list[catalog.CatalogEntry]
) -> tuple[bool, dict[str, dict[str, Any]]]:
    """What THIS institution has done with each catalogue entry: ``(available, key -> state)``.

    The catalogue itself is platform-wide; this is the only tenant-bound part (RLS on
    ``dataset_setup_items``). ``available`` is False while migration 0020 is not applied: the
    catalogue still works, it just cannot say what the institution imported.
    """
    try:
        items = list(
            (
                await ctx.db.execute(
                    select(DatasetSetupItem).execution_options(populate_existing=True)
                )
            ).scalars()
        )
    except ProgrammingError as exc:
        await ctx.db.rollback()
        if "dataset_setup" in str(exc):
            return False, {}
        raise
    course_ids = [i.course_id for i in items if i.course_id is not None]
    courses: dict[uuid.UUID, Course] = {}
    if course_ids:
        rows = await ctx.db.execute(select(Course).where(Course.id.in_(course_ids)))
        courses = {c.id: c for c in rows.scalars()}
    by_key = {e.key: e for e in entries}
    copied = await runs.completed_copies(ctx.db)
    out: dict[str, dict[str, Any]] = {}
    for item in items:
        stalled = _is_stalled(item)
        course = courses.get(item.course_id) if item.course_id else None
        entry = by_key.get(item.dataset_key)
        out[item.dataset_key] = {
            "status": "failed" if stalled else _STATE.get(item.status, item.status),
            "itemId": item.id,
            "errorCode": "PROCESSING_STALLED" if stalled else item.error_code,
            "errorMessage": (
                "Processing stopped before it finished. Retry to continue."
                if stalled
                else item.error_message
            ),
            "courseId": item.course_id if course else None,
            "courseCode": course.code if course else None,
            "courseTitle": course.title if course else None,
            "courseRemoved": bool(item.course_id and course is None),
            "updateAvailable": _update_available(item, entry.sha256 if entry else None, copied),
            "updatedAt": item.updated_at,
        }
    for combined in (e for e in entries if e.kind == selection.COMBINED):
        parts = [
            {
                "key": c["key"],
                "title": by_key[c["key"]].title if c["key"] in by_key else c["key"],
                "status": (out.get(c["key"]) or {"status": "not_imported"})["status"],
            }
            for c in combined.components
        ]
        out[combined.key] = {
            "status": selection.combined_status([p["status"] for p in parts]),
            "components": parts,
        }
    return True, out


# ------------------------------------------------------------ newer version: compare and update (Option A)
# A newer catalogue package is NEVER applied to the course an institution already has. The only
# write path is ``schedule_update_copy``: the new package is imported as a SEPARATE draft course
# (own code), recorded as an ``update_copy`` run. Nothing is published or assigned.
_CODE_OK = re.compile(r"^[A-Z0-9][A-Z0-9._-]{0,49}$")


async def _require_history(ctx: AuthContext) -> None:
    if not await runs.runs_ready(ctx.db):
        raise ServiceUnavailableError(
            "Dataset version updates are not available yet: the database update has not been "
            "applied.",
            code="DATASET_HISTORY_NOT_READY",
        )


async def _code_taken(ctx: AuthContext, code: str) -> bool:
    if await ctx.db.scalar(select(Course.id).where(Course.code == code)) is not None:
        return True
    pending = await ctx.db.scalar(
        select(DatasetSetupRun.id).where(
            DatasetSetupRun.course_code_override == code,
            DatasetSetupRun.status.in_(("queued", "processing")),
        )
    )
    return pending is not None


async def suggest_course_code(
    ctx: AuthContext, package_code: str | None, version: str | None, key: str
) -> str:
    """``<package code>-V<version>`` (or ``-UPDATE``), numbered ``-2``, ``-3`` ... until it is free
    in THIS institution (course codes are unique per institution)."""
    base = (package_code or key).strip().upper()
    tail = re.sub(r"[^A-Z0-9.]+", "-", (version or "").upper()).strip("-.")
    base = re.sub(r"[^A-Z0-9._-]+", "-", base).strip("-")[:30] or "COURSE"
    base = f"{base}-V{tail}"[:44] if tail else f"{base}-UPDATE"
    candidate, n = base, 1
    while await _code_taken(ctx, candidate):
        n += 1
        candidate = f"{base}-{n}"
    return candidate


async def _installed(ctx: AuthContext, item: DatasetSetupItem) -> dict[str, Any]:
    package = await ctx.db.get(ContentImport, item.import_id) if item.import_id else None
    report = package.report if package is not None and isinstance(package.report, dict) else {}
    raw = report.get(importing.IMPORT_KEY)
    section: dict[str, Any] = raw if isinstance(raw, dict) else {}
    course = await ctx.db.get(Course, item.course_id) if item.course_id else None
    version: str | None = None
    if await runs.runs_ready(ctx.db):
        version = await ctx.db.scalar(
            select(DatasetSetupRun.dataset_version)
            .where(
                DatasetSetupRun.item_id == item.id,
                DatasetSetupRun.package_sha256 == item.package_sha256,
                DatasetSetupRun.dataset_version.is_not(None),
            )
            .order_by(DatasetSetupRun.queued_at.desc())
            .limit(1)
        )
    counts = section.get("counts")
    id_map = section.get("idMap")
    return {
        "sha256": item.package_sha256,
        "version": version,  # None when it was never recorded (history starts with migration 0021)
        "courseId": item.course_id if course else None,
        "courseCode": course.code if course else None,
        "courseTitle": course.title if course else None,
        "courseRemoved": bool(item.course_id and course is None),
        "counts": counts if isinstance(counts, dict) else None,
        "idMap": id_map if isinstance(id_map, dict) else None,
    }


def _diff(old: dict[str, Any] | None, new: dict[str, dict[str, str]]) -> dict[str, Any] | None:
    """Key-level comparison of what was imported with the new package (read-only)."""
    if old is None:
        return None
    out: dict[str, Any] = {}
    for kind in ("modules", "sections", "lessons"):
        before = set((old.get(kind) or {}).keys())
        after = new.get(kind, {})
        out[kind] = {
            "added": [{"key": k, "title": t} for k, t in after.items() if k not in before],
            "removed": [{"key": k} for k in sorted(before) if k not in after],
            "unchanged": len(before & set(after)),
        }
    return out


async def compare_update(ctx: AuthContext, settings: Settings, key: str) -> dict[str, Any]:
    """Read-only: what a newer catalogue package would bring compared with what this institution
    imported. Writes nothing and starts nothing."""
    item = (
        await ctx.db.execute(
            select(DatasetSetupItem).where(
                DatasetSetupItem.domain == catalog.COURSES, DatasetSetupItem.dataset_key == key
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise BusinessRuleError(
            "This institution has not imported this dataset.", code="DATASET_NOT_IMPORTED"
        )
    entry = await catalog.aget_entry(settings, key)
    installed = await _installed(ctx, item)
    available = bool(entry and entry.import_ready and entry.sha256 != item.package_sha256)
    structure = await catalog.amanifest_structure(settings, entry) if entry and available else None
    existing: list[dict[str, Any]] = []
    if await runs.runs_ready(ctx.db):
        rows = (
            await ctx.db.execute(
                select(DatasetSetupRun)
                .where(
                    DatasetSetupRun.item_id == item.id, DatasetSetupRun.run_kind == "update_copy"
                )
                .order_by(DatasetSetupRun.queued_at.desc())
            )
        ).scalars()
        existing = [runs.run_out(r, stalled=_run_stalled(r)) for r in rows]
    latest_sha = entry.sha256 if entry else None
    active = any(
        r["status"] in ("queued", "processing") and r["packageSha256"] == latest_sha
        for r in existing
    )
    done = any(r["status"] == "completed" and r["packageSha256"] == latest_sha for r in existing)
    history_ready = await runs.runs_ready(ctx.db)
    return {
        "key": key,
        "title": entry.title if entry else key,
        # a version already imported as a separate copy is no longer offered; a later one is
        "updateAvailable": available and not done,
        "canUpdate": bool(
            available and item.status == "completed" and history_ready and not active and not done
        ),
        "message": (
            None
            if available
            else "The catalogue holds the same package that was imported, or the new package "
            "is not import-ready."
        ),
        "installed": {k: v for k, v in installed.items() if k != "idMap"},
        "latest": (
            {
                "sha256": entry.sha256,
                "version": entry.version,
                "sizeBytes": entry.size_bytes,
                "courseCode": entry.course_code,
                "counts": dict(entry.counts) if entry.counts else None,
            }
            if entry and available
            else None
        ),
        "changes": _diff(installed["idMap"], structure) if structure else None,
        "suggestedCourseCode": (
            await suggest_course_code(ctx, entry.course_code, entry.version, key)
            if entry and available
            else None
        ),
        "alreadyImportedAsCopy": done,
        "updateInProgress": active,
        "updates": existing,
        "note": (
            "Importing creates a separate draft course. Your current course, its content, "
            "student progress and enrollment are not changed, and nothing is published or "
            "assigned."
        ),
    }


async def _retire_old_update_packages(
    ctx: AuthContext,
    storage: ObjectStorage,
    settings: Settings,
    previous: list[DatasetSetupRun],
) -> None:
    """The package of an earlier FAILED or stalled update attempt is replaced, not reused (best
    effort, only a package this user may delete)."""
    for r in previous:
        if r.status not in ("failed", "queued", "processing") or r.import_id is None:
            continue
        old = await ctx.db.get(ContentImport, r.import_id)
        if old is None or old.status in ("deleted", "uploading", "completed"):
            continue
        if old.created_by != ctx.user_id:
            continue
        try:
            if importing.has_staging(old):
                await validation.purge_staging(
                    storage, ctx.tenant_id, old.id, old, ZipLimits.from_settings(settings)
                )
            await packages.delete_package(ctx, storage, old.id)
        except Exception:  # noqa: BLE001 - a leftover object must not block the update
            logger.warning("dataset_update_old_package_cleanup_failed")


async def schedule_update_copy(
    ctx: AuthContext,
    storage: ObjectStorage,
    settings: Settings,
    key: str,
    *,
    expected_sha256: str,
    course_code: str | None,
) -> tuple[uuid.UUID, dict[str, Any]]:
    """Queue ONE ``update_copy`` run: the newer package as a separate draft course. Returns the run
    id (the router queues the job AFTER it commits). Needs the same permissions as an import."""
    await _require_history(ctx)
    setup = await get_setup(ctx, lock=True)  # one start/update at a time per institution
    if setup is None:
        raise BusinessRuleError("Configure Dataset Setup first.", code="DEFAULT_NOT_SELECTED")
    item = (
        await ctx.db.execute(
            select(DatasetSetupItem)
            .where(DatasetSetupItem.domain == catalog.COURSES, DatasetSetupItem.dataset_key == key)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if item is None or item.status != "completed":
        raise BusinessRuleError(
            "Only a dataset this institution has already imported can be updated.",
            code="DATASET_NOT_IMPORTED",
        )
    entry = await catalog.aget_entry(settings, key)
    dataset = entry.as_default() if entry else None
    if entry is None or dataset is None:
        raise BusinessRuleError(
            "The newer package is not available for import.", code="DATASET_NOT_AVAILABLE"
        )
    if dataset.sha256 == item.package_sha256:
        raise BusinessRuleError(
            "This institution already has this version.", code="NO_UPDATE_AVAILABLE"
        )
    if expected_sha256 != dataset.sha256:
        raise ConflictError(
            "The catalogue changed after you reviewed it. Review the update again.",
            code="CATALOGUE_CHANGED",
        )
    previous = list(
        (
            await ctx.db.execute(
                select(DatasetSetupRun)
                .where(
                    DatasetSetupRun.item_id == item.id, DatasetSetupRun.run_kind == "update_copy"
                )
                .with_for_update()
            )
        ).scalars()
    )
    for r in previous:
        if r.package_sha256 != dataset.sha256:
            continue
        if r.status == "completed":
            raise BusinessRuleError(
                "This version was already imported as a separate course.",
                code="UPDATE_ALREADY_IMPORTED",
            )
        if r.status in ("queued", "processing") and not _run_stalled(r):
            raise BusinessRuleError(
                "An update of this dataset is already in progress.", code="UPDATE_IN_PROGRESS"
            )
    # Earlier update attempts that never finished (job lost) are closed now, so they neither block
    # nor reserve a course code; finished (completed / failed) runs stay exactly as they were.
    for r in previous:
        runs.close_stalled(r)
    await ctx.db.flush()
    if course_code:
        code = course_code.strip().upper()
        if not _CODE_OK.match(code):
            raise BusinessRuleError(
                "Use letters, digits, dots, hyphens and underscores (up to 50 characters).",
                code="COURSE_CODE_INVALID",
            )
        if await _code_taken(ctx, code):
            suggestion = await suggest_course_code(ctx, entry.course_code, entry.version, key)
            raise ConflictError(
                f"A course with code {code!r} already exists.",
                code="COURSE_CODE_EXISTS",
                details=[{"suggested": suggestion}],
            )
    else:
        code = await suggest_course_code(ctx, entry.course_code, entry.version, key)
    await _retire_old_update_packages(ctx, storage, settings, previous)
    fresh = await _fresh_package(ctx, storage, settings, dataset)
    attempt = max((r.attempt for r in previous), default=0) + 1
    run = DatasetSetupRun(
        tenant_id=ctx.tenant_id,
        item_id=item.id,
        domain=item.domain,
        dataset_key=item.dataset_key,
        attempt=attempt,
        run_kind="update_copy",
        dataset_version=entry.version,
        package_sha256=dataset.sha256,
        package_size_bytes=dataset.size_bytes,
        import_id=fresh.id,
        course_code_override=code,
        status="queued",
        requested_by=ctx.user_id,
        queued_at=datetime.now(UTC),
    )
    ctx.db.add(run)
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.dataset_setup.update_copy_started",
        "dataset_setup",
        setup.id,
        {
            "key": key,
            "runId": str(run.id),
            "fromSha256": item.package_sha256,
            "toSha256": dataset.sha256,
            "toVersion": entry.version,
            "courseCode": code,
            "attempt": attempt,
        },
    )
    return run.id, runs.run_out(run)

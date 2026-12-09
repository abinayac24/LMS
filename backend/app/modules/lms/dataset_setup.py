"""Dataset Setup API: choose how an institution's Courses and Coding content is populated, start
the processing of the default datasets, watch it and retry failures.

* Manual uploads are NOT re-implemented here: they use the existing ``/import-packages`` endpoints.
* Saving a choice imports nothing; default datasets are processed only by an explicit ``start``.
* The default package goes through the same validate -> import worker pipeline as an upload and
  becomes a DRAFT course (publishing stays a separate step with its own permission).
* Permission: the same as uploading an import package (``course.create``); changing the choice or
  starting/retrying also needs ``course.content.manage`` (what the import itself requires).
"""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, Request, status
from pydantic import Field
from sqlalchemy.exc import ProgrammingError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ServiceUnavailableError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.lms.files import storage_for
from app.modules.lms.services import dataset_setup as svc
from app.queue.jobs import enqueue

router = APIRouter(tags=["lms-dataset-setup"])

Mode = Literal["default", "manual", "both"]


class DatasetConfigIn(StrictRequest):
    courses_mode: Mode
    coding_mode: Mode
    version: int | None = None


class DatasetItemOut(CamelModel):
    id: uuid.UUID
    domain: str
    key: str
    title: str
    status: str
    error_code: str | None = None
    error_message: str | None = None
    attempts: int
    import_id: uuid.UUID | None = None
    import_status: str | None = None
    course_id: uuid.UUID | None = None
    course_code: str | None = None
    course_title: str | None = None
    course_removed: bool = False
    course_status: str | None = None
    updated_at: datetime
    created_at: datetime
    package_sha256: str
    dataset_version: str | None = None
    update_available: bool = False
    #: the platform revoked or rejected exactly the package this institution imported (the copy is kept;
    #: only the platform administrator can quarantine it)
    governance_revoked: bool = False
    #: a failed item can be retried only while the catalogue still offers its package as import-ready; when it
    #: cannot, ``retry_blocked_reason`` says why (``GOVERNANCE_REVOKED``, ``NOT_IMPORTABLE`` or ``DATASET_MISSING``)
    retryable: bool = False
    retry_blocked_reason: str | None = None


class DefaultDatasetOut(CamelModel):
    key: str
    domain: str
    title: str
    course_code: str | None = None
    size_bytes: int
    started: bool
    version: str | None = None
    subject: str | None = None
    level: str | None = None
    category: str | None = None
    provider: str = "native_course"
    dependencies: list[str] = Field(default_factory=list)
    update_available: bool = False
    #: externally sourced packages only (an approved one, since only import-ready entries are listed here)
    source: dict[str, str] | None = None
    governance: dict[str, Any] | None = None


class SelectionIn(StrictRequest):
    """A chosen combination of catalogue datasets (one or several)."""

    keys: list[str] = Field(min_length=1, max_length=50)


class StartIn(StrictRequest):
    """Optional body of start/retry: omit it to process every import-ready dataset."""

    keys: list[str] | None = Field(default=None, min_length=1, max_length=50)


class PreviewRowOut(CamelModel):
    key: str
    title: str
    course_code: str | None = None
    version: str | None = None
    sha256: str | None = None
    size_bytes: int | None = None
    counts: dict[str, int] | None = None
    action: Literal["will_import", "will_retry", "already_imported", "in_progress", "unavailable"]
    reason: str | None = None
    via: list[str] = Field(default_factory=lambda: ["selected"])


class PreviewSummaryOut(CamelModel):
    selected: int
    will_import: int
    will_retry: int
    already_imported: int
    in_progress: int
    unavailable: int
    modules: int
    lessons: int
    can_start: bool


PreviewAction = Literal["will_import", "will_retry", "already_imported", "in_progress", "unavailable"]


class PreviewComponentOut(CamelModel):
    key: str
    title: str
    action: PreviewAction


class PreviewChosenOut(CamelModel):
    """One entry the administrator chose (a plain or a combined dataset) with its parts."""

    key: str
    title: str
    kind: Literal["dataset", "combined"]
    action: PreviewAction
    components: list[PreviewComponentOut] = Field(default_factory=list)


class SelectionPreviewOut(CamelModel):
    datasets: list[PreviewRowOut]
    selection: list[PreviewChosenOut] = Field(default_factory=list)
    summary: PreviewSummaryOut


class ProblemOut(CamelModel):
    code: str
    message: str


class CombinedComponentOut(CamelModel):
    """This institution's state of one component of a combined dataset."""

    key: str
    title: str
    version: str | None = None
    import_ready: bool = False
    status: Literal["not_imported", "queued", "processing", "imported", "failed"]
    course_id: uuid.UUID | None = None
    course_code: str | None = None
    course_status: str | None = None
    error_message: str | None = None


class CombinedDatasetOut(CamelModel):
    """A combined catalogue dataset with this institution's per-component and overall status
    (derived from the component items: nothing is stored for the combination itself)."""

    key: str
    domain: str
    title: str
    description: str | None = None
    version: str | None = None
    category: str | None = None
    subject: str | None = None
    level: str | None = None
    provider: str = "native_course"
    import_ready: bool
    problems: list[ProblemOut] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    status: Literal["not_imported", "queued", "processing", "imported", "failed", "partial"]
    components: list[CombinedComponentOut]


class DatasetRunOut(CamelModel):
    """One attempt (import, retry or update_copy) of a dataset: the history row."""

    id: uuid.UUID
    item_id: uuid.UUID
    key: str
    attempt: int
    kind: Literal["import", "retry", "update_copy"]
    dataset_version: str | None = None
    package_sha256: str
    package_size_bytes: int | None = None
    import_id: uuid.UUID | None = None
    course_id: uuid.UUID | None = None
    course_code_override: str | None = None
    status: Literal["queued", "processing", "completed", "failed", "cancelled"]
    error_code: str | None = None
    error_message: str | None = None
    requested_by: uuid.UUID
    queued_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class UpdateIn(StrictRequest):
    """Explicit confirmation to import a newer version as a SEPARATE draft course."""

    confirm: Literal[True]
    expected_sha256: str = Field(min_length=64, max_length=64)  # the version the admin reviewed
    course_code: str | None = Field(default=None, max_length=50)


class CodingInfoOut(CamelModel):
    default_available: bool
    manual_available: bool
    message: str


class DatasetSetupOut(CamelModel):
    configured: bool
    status: Literal["not_configured", "saved", "processing", "completed", "failed"]
    courses_mode: str | None = None
    coding_mode: str | None = None
    version: int | None = None
    items: list[DatasetItemOut]
    history_available: bool = False
    runs: list[DatasetRunOut] = Field(default_factory=list)
    defaults: list[DefaultDatasetOut]
    combined: list[CombinedDatasetOut] = Field(default_factory=list)
    coding: CodingInfoOut


@asynccontextmanager
async def _schema_ready(ctx: AuthContext) -> AsyncIterator[None]:
    """The tables arrive with migration 0020 (kept in ``alembic/proposed`` until reviewed). Until
    it is applied, answer with a clear 503 instead of an internal error."""
    try:
        yield
    except ProgrammingError as exc:
        await ctx.db.rollback()
        if "dataset_setup" in str(exc):
            raise ServiceUnavailableError(
                "Dataset Setup is not available yet: the database update has not been applied.",
                code="DATASET_SETUP_NOT_READY",
            ) from None
        raise


async def _state(request: Request, ctx: AuthContext) -> dict[str, Any]:
    return ok(
        DatasetSetupOut.model_validate(await svc.build_state(ctx, request.app.state.settings))
    )


@router.get(
    "/dataset-setup",
    response_model=Envelope[DatasetSetupOut],
    summary="This institution's dataset choice, default-dataset progress and available defaults",
)
async def get_dataset_setup(
    request: Request, ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))
) -> dict[str, Any]:
    async with _schema_ready(ctx):
        return await _state(request, ctx)


@router.put(
    "/dataset-setup",
    response_model=Envelope[DatasetSetupOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Save the Courses / Coding choice (imports nothing)",
)
async def save_dataset_setup(
    request: Request,
    body: DatasetConfigIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    async with _schema_ready(ctx):
        await svc.save_config(ctx, body.courses_mode, body.coding_mode, body.version)
        payload = await _state(request, ctx)
    await ctx.db.commit()
    return payload


async def _process(
    request: Request, ctx: AuthContext, *, only_failed: bool, keys: list[str] | None = None
) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    settings = request.app.state.settings
    async with _schema_ready(ctx):
        scheduled = await svc.schedule_default_courses(
            ctx, storage_for(request), settings, only_failed=only_failed, keys=keys
        )
        payload = await _state(request, ctx)
    await ctx.db.commit()
    for item_id, attempt in scheduled:  # after the commit: the job must find the committed rows
        await enqueue(
            request.app,
            "run_dataset_setup_item",
            str(ctx.tenant_id),
            str(item_id),
            job_id=f"dataset-setup:{item_id}:{attempt}",
        )
    return payload


@router.post(
    "/dataset-setup/start",
    response_model=Envelope[DatasetSetupOut],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(write_rate_limit)],
    summary="Queue processing of the default course datasets (completed ones are skipped)",
)
async def start_dataset_setup(
    request: Request,
    body: StartIn | None = None,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    return await _process(request, ctx, only_failed=False, keys=body.keys if body else None)


@router.post(
    "/dataset-setup/retry",
    response_model=Envelope[DatasetSetupOut],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(write_rate_limit)],
    summary="Queue only the failed (or stalled) default datasets again",
)
async def retry_dataset_setup(
    request: Request,
    body: StartIn | None = None,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    return await _process(request, ctx, only_failed=True, keys=body.keys if body else None)


@router.post(
    "/dataset-setup/preview",
    response_model=Envelope[SelectionPreviewOut],
    summary="Import summary for a chosen combination of datasets (read-only, imports nothing)",
)
async def preview_dataset_selection(
    request: Request,
    body: SelectionIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    async with _schema_ready(ctx):
        return ok(
            SelectionPreviewOut.model_validate(
                await svc.preview_selection(ctx, request.app.state.settings, body.keys)
            )
        )


@router.get(
    "/dataset-setup/updates/{key}",
    summary="Read-only comparison of a newer catalogue version with what this institution imported",
)
async def compare_dataset_update(
    request: Request,
    key: str,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    async with _schema_ready(ctx):
        return ok(await svc.compare_update(ctx, request.app.state.settings, key))


@router.post(
    "/dataset-setup/updates/{key}",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(write_rate_limit)],
    summary="Import a newer version as a SEPARATE draft course (the original is never changed)",
)
async def start_dataset_update(
    request: Request,
    key: str,
    body: UpdateIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    async with _schema_ready(ctx):
        run_id, run = await svc.schedule_update_copy(
            ctx,
            storage_for(request),
            request.app.state.settings,
            key,
            expected_sha256=body.expected_sha256,
            course_code=body.course_code,
        )
    await ctx.db.commit()
    await enqueue(
        request.app,
        "run_dataset_update_run",
        str(ctx.tenant_id),
        str(run_id),
        job_id=f"dataset-update:{run_id}",
    )
    return ok(DatasetRunOut.model_validate(run))

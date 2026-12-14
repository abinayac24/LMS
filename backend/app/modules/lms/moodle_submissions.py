"""Moodle backup (.mbz) submission API (Institution Admin > Dataset Setup > Moodle course backups).

Marker for every route: ``course.create`` (the same permission as Dataset Setup and package imports); uploading and
retrying also need ``course.content.manage``. Whether uploads are accepted at all is decided by the server's D6 policy
gate (``services.moodle_submissions.upload_policy``), never by the request.

A submission ends in ``awaiting_platform_review``. Nothing here approves, imports or publishes anything.
"""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.exc import ProgrammingError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import BusinessRuleError, ServiceUnavailableError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.lms.files import storage_for
from app.modules.lms.moodle_models import MoodleSubmission
from app.modules.lms.services import dataset_trust as trust_store
from app.modules.lms.services import moodle_review as review
from app.modules.lms.services import moodle_submissions as svc
from app.queue.jobs import enqueue

router = APIRouter(tags=["lms"])


def ctx_settings(request: Request) -> Any:
    return request.app.state.settings


_PERM = P.COURSE_CREATE

NEXT_STEP = {
    "uploading": "The upload is in progress.",
    "uploaded": "Queued for scanning.",
    "scanning": "The server is checking the archive and scanning every file for malware.",
    "converting": "The backup is being converted to an AgnoHire course package.",
    "validating": "The generated package is being validated.",
    "awaiting_platform_review": (
        "Converted and validated. A platform reviewer must now verify the rights, privacy and unsupported activities "
        "and approve this exact package. Nothing can be imported until that approval exists."
    ),
    "importing": "Importing as a draft course. Nothing is published.",
    "imported": "Imported as a draft course. Review it, then publish it yourself when it is ready.",
    "import_failed": "The import did not finish. Read the message, then retry.",
}
IMPORT_NEXT = {
    "approved": "The platform approved this package. You can now import it as a draft course.",
    "rejected": "A platform reviewer rejected this package. It cannot be imported.",
    "revoked": "The platform revoked its approval of this package. It cannot be imported.",
    "stale": "The platform approval no longer matches this package. It cannot be imported.",
}


@asynccontextmanager
async def _tables_ready(ctx: AuthContext) -> AsyncIterator[None]:
    """The submissions table comes from a migration that may not be applied to this database yet: answer 503, not 500."""
    try:
        yield
    except ProgrammingError as exc:
        await ctx.db.rollback()
        if "moodle_submissions" in str(exc):
            raise ServiceUnavailableError(
                "Moodle submissions are not available yet: the database update has not been applied.",
                code="MOODLE_SUBMISSIONS_NOT_READY",
            ) from None
        raise


class PolicyOut(CamelModel):
    mode: str
    accepting: bool
    code: str | None = None
    message: str
    real_backups_accepted: bool
    max_size_mb: int


class SubmissionOut(CamelModel):
    id: uuid.UUID
    status: str
    filename: str
    size_bytes: int | None = None
    sha256: str | None = None
    original_state: str
    dataset_key: str | None = None
    rights_claim: dict[str, Any] | None = None
    scan: dict[str, Any] | None = None
    conversion: dict[str, Any] | None = None
    validation: dict[str, Any] | None = None
    package_sha256: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    attempt: int
    can_retry: bool
    next_step: str | None = None
    platform_review: dict[str, Any] | None = None
    can_import: bool = False
    course_id: uuid.UUID | None = None
    import_error_code: str | None = None
    import_error_message: str | None = None
    import_attempt: int = 0
    created_at: Any
    updated_at: Any


def _scan_view(scan: dict[str, Any] | None) -> dict[str, Any] | None:
    if scan is None:
        return None
    ev = scan.get("evidence") or {}
    return {
        "status": scan.get("status"),
        "scanner": scan.get("scanner"),
        "scannerVersion": scan.get("scannerVersion"),
        "filesScanned": scan.get("filesScanned"),
        "infectedCount": scan.get("infectedCount"),
        "scannedAt": ev.get("scannedAt"),
        "reason": ev.get("reason"),
        "detections": ev.get("detections") or [],
    }


def _out(row: MoodleSubmission, trust: Any = None) -> SubmissionOut:
    view = review.decision_view(trust, row) if trust is not None and row.package_sha256 else None
    can_import = bool(
        view is not None
        and row.status in review.IMPORTABLE
        and row.import_attempt < review.MAX_IMPORT_ATTEMPTS
        and not view["problems"]
    )
    next_step = NEXT_STEP.get(row.status)
    if view is not None and row.status in review.IMPORTABLE and view["state"] in IMPORT_NEXT:
        next_step = (
            IMPORT_NEXT[view["state"]] if row.status == "awaiting_platform_review" else next_step
        )
    return SubmissionOut(
        id=row.id,
        status=row.status,
        filename=row.original_filename,
        size_bytes=row.size_bytes,
        sha256=row.sha256,
        original_state=row.original_state,
        dataset_key=row.dataset_key,
        rights_claim=row.rights_claim,
        scan=_scan_view(row.scan),
        conversion=row.conversion,
        validation=row.validation,
        package_sha256=row.package_sha256,
        error_code=row.error_code,
        error_message=row.error_message,
        attempt=row.attempt,
        can_retry=svc.can_retry(row),
        next_step=next_step,
        platform_review=view,
        can_import=can_import,
        course_id=row.course_id,
        import_error_code=row.import_error_code,
        import_error_message=row.import_error_message,
        import_attempt=row.import_attempt,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get(
    "/moodle-submissions/policy",
    response_model=Envelope[PolicyOut],
    summary="Is Moodle backup upload available?",
)
async def policy(
    request: Request, ctx: AuthContext = Depends(require_permission(_PERM))
) -> dict[str, Any]:
    settings = request.app.state.settings
    p = svc.upload_policy(settings)
    return ok(
        PolicyOut(
            mode=p.mode,
            accepting=p.accepting,
            code=p.code,
            message=p.message,
            real_backups_accepted=p.real_backups_accepted,
            max_size_mb=int(settings.moodle_upload_max_mb),
        )
    )


@router.post(
    "/moodle-submissions",
    response_model=Envelope[SubmissionOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Upload a Moodle backup (.mbz; raw bytes in the body). Refused while the D6 policy gate is closed.",
)
async def upload(
    request: Request,
    filename: str = Query(min_length=1, max_length=255),
    rights_holder: str | None = Query(default=None, alias="rightsHolder", max_length=500),
    licence: str | None = Query(default=None, max_length=500),
    licence_url: str | None = Query(default=None, alias="licenceUrl", max_length=500),
    attribution: str | None = Query(default=None, max_length=500),
    grant_reference: str | None = Query(default=None, alias="grantReference", max_length=500),
    grant_scope: str | None = Query(default=None, alias="grantScope", max_length=500),
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    settings = request.app.state.settings
    svc.require_accepting(settings)  # the gate comes before a single byte is read
    max_bytes = int(settings.moodle_upload_max_mb) * 1024 * 1024
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > max_bytes:
        raise BusinessRuleError(
            "The backup is larger than the allowed size.", code="SUBMISSION_TOO_LARGE"
        )
    storage = storage_for(request)
    async with _tables_ready(ctx):
        row = await svc.begin(
            ctx,
            settings,
            filename,
            {
                "rightsHolder": rights_holder,
                "licence": licence,
                "licenceUrl": licence_url,
                "attribution": attribution,
                "grantReference": grant_reference,
                "grantScope": grant_scope,
            },
        )
    submission_id = row.id
    await ctx.db.commit()  # the row exists while the bytes stream (no transaction held open)
    try:
        row = await svc.store(ctx, storage, submission_id, request.stream(), max_bytes=max_bytes)
    except BusinessRuleError:
        await ctx.db.commit()  # keep the 'failed' state the service recorded
        raise
    queued_version = row.version
    payload = ok(_out(row))
    await ctx.db.commit()
    await enqueue(
        request.app,
        "process_moodle_submission",
        str(ctx.tenant_id),
        str(submission_id),
        job_id=f"moodle:{submission_id}:{queued_version}",
    )
    return payload


@router.get(
    "/moodle-submissions",
    response_model=Envelope[list[SubmissionOut]],
    summary="My Moodle submissions (newest first)",
)
async def list_submissions(
    request: Request, ctx: AuthContext = Depends(require_permission(_PERM))
) -> dict[str, Any]:
    async with _tables_ready(ctx):
        t = await trust_store.load(ctx_settings(request))
        return ok([_out(r, t) for r in await svc.list_mine(ctx)])


@router.get(
    "/moodle-submissions/{submission_id}",
    response_model=Envelope[SubmissionOut],
    summary="One of my Moodle submissions",
)
async def get_submission(
    request: Request,
    submission_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> dict[str, Any]:
    async with _tables_ready(ctx):
        row = await svc.load(ctx, submission_id)
        return ok(_out(row, await trust_store.load(ctx_settings(request))))


@router.post(
    "/moodle-submissions/{submission_id}/retry",
    response_model=Envelope[SubmissionOut],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(write_rate_limit)],
    summary="Retry a failed submission (never after a malware detection; capped)",
)
async def retry(
    request: Request,
    submission_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    svc.require_accepting(request.app.state.settings)
    row = await svc.load(ctx, submission_id, lock=True)
    await svc.reset_for_retry(ctx, row)
    queued_version = row.version
    payload = ok(_out(row))
    await ctx.db.commit()
    await enqueue(
        request.app,
        "process_moodle_submission",
        str(ctx.tenant_id),
        str(submission_id),
        job_id=f"moodle:{submission_id}:{queued_version}",
    )
    return payload


@router.post(
    "/moodle-submissions/{submission_id}/import",
    response_model=Envelope[SubmissionOut],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(write_rate_limit)],
    summary="Import a platform-approved submission as a DRAFT course of this institution (also the retry)",
)
async def import_submission(
    request: Request,
    submission_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    settings = request.app.state.settings
    async with _tables_ready(ctx):
        row = await svc.request_import(ctx, storage_for(request), settings, submission_id)
        queued_version = row.version
        payload = ok(_out(row, await trust_store.load(settings)))
        await ctx.db.commit()
    await enqueue(
        request.app,
        "run_moodle_submission_import",
        str(ctx.tenant_id),
        str(submission_id),
        job_id=f"moodle-import:{submission_id}:{queued_version}",
    )
    return payload

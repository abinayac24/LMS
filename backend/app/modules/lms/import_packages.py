"""Import packages: upload a ZIP before any course exists (Phase 2 step 1).

Only the staging foundation. Nothing here parses, extracts or imports a package, creates courses or
attaches files. Package bytes are stored apart from course files (``content_files``).
"""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import BusinessRuleError, ConflictError
from app.core.responses import Envelope, ok
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.lms.files import storage_for
from app.modules.lms.models import ContentImport
from app.modules.lms.schemas import ImportPackageOut
from app.modules.lms.services import import_course as importing
from app.modules.lms.services import import_packages as svc
from app.modules.lms.services import import_validation as validation
from app.modules.lms.services.zip_reader import ZipLimits
from app.queue.jobs import enqueue

router = APIRouter(tags=["lms-import-packages"])

# Creating courses is what an import is for, so uploading a package needs the same permission.
_PERM = P.COURSE_CREATE


def _out(row: ContentImport) -> ImportPackageOut:
    return ImportPackageOut(
        id=row.id,
        kind=row.kind,
        status=row.status,
        filename=row.original_filename,
        size_bytes=row.size_bytes,
        sha256=row.sha256,
        error_code=row.error_code,
        error_message=row.error_message,
        created_at=row.created_at,
        uploaded_at=row.uploaded_at,
        manifest_sha256=row.manifest_sha256,
        report=row.report,
    )


@router.post(
    "/import-packages",
    response_model=Envelope[ImportPackageOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Upload an import package (raw ZIP bytes in the body; no course needed)",
)
async def upload_package(
    request: Request,
    filename: str = Query(min_length=1, max_length=255),
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> dict[str, Any]:
    settings = request.app.state.settings
    max_bytes = int(settings.import_max_package_mb) * 1024 * 1024
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > max_bytes:
        raise BusinessRuleError(
            "The package is larger than the allowed size.", code="PACKAGE_TOO_LARGE"
        )
    storage = storage_for(request)
    row = await svc.begin_package(ctx, storage, filename)
    import_id = row.id
    await ctx.db.commit()  # the row exists while the bytes stream (no transaction held open)
    try:
        row = await svc.store_package(
            ctx, storage, import_id, request.stream(), max_bytes=max_bytes
        )
    except BusinessRuleError:
        await ctx.db.commit()  # keep the 'failed' state the service recorded
        raise
    payload = ok(_out(row))
    await ctx.db.commit()
    return payload


@router.get(
    "/import-packages",
    response_model=Envelope[list[ImportPackageOut]],
    summary="My import packages (newest first)",
)
async def list_packages(ctx: AuthContext = Depends(require_permission(_PERM))) -> dict[str, Any]:
    return ok([_out(r) for r in await svc.list_packages(ctx)])


@router.get(
    "/import-packages/{import_id}",
    response_model=Envelope[ImportPackageOut],
    summary="One of my import packages",
)
async def get_package(
    import_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(_PERM))
) -> dict[str, Any]:
    return ok(_out(await svc.load_package(ctx, import_id)))


@router.post(
    "/import-packages/{import_id}/validate",
    response_model=Envelope[ImportPackageOut],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(write_rate_limit)],
    summary="Queue validation and extraction of an uploaded package (uploaded -> ready | failed)",
)
async def validate_package(
    request: Request,
    import_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> dict[str, Any]:
    row = await svc.load_package(ctx, import_id, lock=True)
    if row.status in ("validating", "ready") and not validation.can_start(row):
        return ok(_out(row))  # already running or finished: repeating the request is harmless
    retry_failed = row.status == "failed" and row.error_code in validation.TRANSIENT_CODES
    if not (validation.can_start(row) or retry_failed):
        raise ConflictError(
            "This package cannot be validated in its current state.", code="IMPORT_STATE"
        )
    if retry_failed:
        if row.size_bytes is None or row.sha256 is None:
            raise ConflictError("Upload the package again.", code="IMPORT_STATE")
        row.status = "uploaded"
        row.error_code = None
        row.error_message = None
        row.report = None
        row.updated_by = ctx.user_id
        row.version += 1
        await ctx.db.flush()
    # one job id per attempt (the version changes whenever the row is claimed or reset)
    queued_version = row.version
    payload = ok(_out(row))
    await ctx.db.commit()
    await enqueue(
        request.app,
        "validate_import_package",
        str(ctx.tenant_id),
        str(import_id),
        job_id=f"import-validate:{import_id}:{queued_version}",
    )
    return payload


@router.post(
    "/import-packages/{import_id}/import",
    response_model=Envelope[ImportPackageOut],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(write_rate_limit)],
    summary="Queue the import of a validated package as a DRAFT course (ready -> completed | failed)",
)
async def import_package(
    request: Request,
    import_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> dict[str, Any]:
    # the worker re-checks both permissions; failing here just spares a pointless job
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    row = await svc.load_package(ctx, import_id, lock=True)
    if row.status in ("importing", "completed") and not importing.can_start_import(row):
        return ok(_out(row))  # already running or finished: repeating the request is harmless
    retry_failed = importing.can_retry_import(row)
    if not (importing.can_start_import(row) or retry_failed):
        raise ConflictError(
            "Only a validated (ready) package can be imported.", code="IMPORT_STATE"
        )
    if retry_failed:
        row.status = "ready"  # staging is intact; the retry restarts from scratch
        row.error_code = None
        row.error_message = None
        row.report = importing.with_import(row, status="retrying")
        row.updated_by = ctx.user_id
        row.version += 1
        await ctx.db.flush()
    queued_version = row.version  # one job id per attempt
    payload = ok(_out(row))
    await ctx.db.commit()
    await enqueue(
        request.app,
        "import_course_job",
        str(ctx.tenant_id),
        str(import_id),
        job_id=f"import-course:{import_id}:{queued_version}",
    )
    return payload


@router.delete(
    "/import-packages/{import_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete an import package (the stored file and any staged files are removed)",
)
async def delete_package(
    request: Request,
    import_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(_PERM)),
) -> Response:
    storage = storage_for(request)
    row = await svc.load_package(ctx, import_id)
    if importing.has_staging(row):  # a ready package, or one whose import failed
        limits = ZipLimits.from_settings(request.app.state.settings)
        await validation.purge_staging(storage, ctx.tenant_id, import_id, row, limits)
    await svc.delete_package(ctx, storage, import_id)
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

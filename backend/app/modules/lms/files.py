"""Learning-resource files: chunked upload, listing, deletion and signed access URLs (staff).

Upload flow (every request stays small; nothing is buffered as a whole file):

1. ``POST   /courses/{id}/files``                    declare name + size -> id, part size, part count
2. ``PUT    /courses/{id}/files/{fid}/parts/{n}``    one raw part (idempotent: resend to retry)
3. ``POST   /courses/{id}/files/{fid}/complete``     verify parts + size, assemble, validate the
                                                      file's magic bytes, mark it ready
The bytes live in object storage under ``tenants/<tenant>/lms/``; PostgreSQL keeps metadata only.
"""

import hashlib
import math
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import delete, func, or_, select

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.config import Settings
from app.core.errors import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    ValidationFailedError,
)
from app.core.responses import Envelope, ok
from app.core.storage import ObjectStorage, StorageLimitExceeded, get_storage, tenant_key
from app.entitlements import limits
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.lms.common import course_for, user_names
from app.modules.lms.file_tokens import create_file_token
from app.modules.lms.filetypes import (
    SNIFF_BYTES,
    clean_filename,
    file_type_for,
    max_bytes,
)
from app.modules.lms.models import (
    AssignmentResource,
    AssignmentSubmissionFile,
    ContentFile,
    ContentFilePart,
    CourseLessonResource,
)
from app.modules.lms.schemas import FileAccessIn, FileAccessOut, FileDeclareIn, FileOut, PartOut
from app.modules.people.models import StudentProfile

router = APIRouter(tags=["lms-files"])

STALE_AFTER = timedelta(hours=24)


def storage_for(request: Request) -> ObjectStorage:
    settings: Settings = request.app.state.settings
    return get_storage(settings)


def file_key(tenant_id: uuid.UUID, file_id: uuid.UUID) -> str:
    return tenant_key(tenant_id, "lms", "files", str(file_id))


def part_key(tenant_id: uuid.UUID, file_id: uuid.UUID, number: int) -> str:
    return tenant_key(tenant_id, "lms", "uploads", str(file_id), f"part-{number}")


async def _load_file(
    ctx: AuthContext, course_id: uuid.UUID, file_id: uuid.UUID, *, lock: bool = False
) -> ContentFile:
    stmt = select(ContentFile).where(
        ContentFile.id == file_id,
        ContentFile.course_id == course_id,
        ContentFile.status != "deleted",
    )
    if lock:
        stmt = stmt.with_for_update()
    found = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if found is None:
        raise NotFoundError("File not found")
    return found


async def _drop_parts(
    ctx: AuthContext, storage: ObjectStorage, file: ContentFile, numbers: list[int]
) -> None:
    for n in numbers:
        await storage.delete(part_key(ctx.tenant_id, file.id, n))
    await ctx.db.execute(
        delete(ContentFilePart).where(
            ContentFilePart.file_id == file.id, ContentFilePart.part_number.in_(numbers or [0])
        )
    )


async def _received(ctx: AuthContext, file_id: uuid.UUID) -> list[int]:
    return list(
        (
            await ctx.db.execute(
                select(ContentFilePart.part_number)
                .where(ContentFilePart.file_id == file_id)
                .order_by(ContentFilePart.part_number)
            )
        ).scalars()
    )


async def _purge_stale(ctx: AuthContext, storage: ObjectStorage, course_id: uuid.UUID) -> None:
    """Abandoned uploads (pending for over a day) of this course are cleaned up opportunistically
    whenever someone starts a new upload: parts are removed and the row is marked deleted."""
    cutoff = datetime.now(UTC) - STALE_AFTER
    stale = (
        (
            await ctx.db.execute(
                select(ContentFile)
                .where(
                    ContentFile.course_id == course_id,
                    ContentFile.status == "pending",
                    ContentFile.created_at < cutoff,
                )
                .limit(20)
            )
        )
        .scalars()
        .all()
    )
    for file in stale:
        await _drop_parts(ctx, storage, file, await _received(ctx, file.id))
        file.status = "deleted"
        file.deleted_at = datetime.now(UTC)


async def file_out(ctx: AuthContext, files: list[ContentFile]) -> list[FileOut]:
    if not files:
        return []
    ids = [f.id for f in files]
    used = set(
        (
            await ctx.db.execute(
                select(CourseLessonResource.file_id).where(CourseLessonResource.file_id.in_(ids))
            )
        ).scalars()
    )
    pending = [f.id for f in files if f.status == "pending"]
    parts: dict[uuid.UUID, list[int]] = {}
    if pending:
        rows = (
            await ctx.db.execute(
                select(ContentFilePart.file_id, ContentFilePart.part_number)
                .where(ContentFilePart.file_id.in_(pending))
                .order_by(ContentFilePart.part_number)
            )
        ).all()
        for fid, number in rows:
            parts.setdefault(fid, []).append(number)
    names = await user_names(ctx, [f.created_by for f in files])
    from app.modules.lms.filetypes import BY_EXTENSION

    return [
        FileOut(
            id=f.id,
            course_id=f.course_id,
            filename=f.original_filename,
            extension=f.extension,
            category=f.category,
            content_type=f.content_type,
            status=f.status,
            declared_size_bytes=f.declared_size_bytes,
            size_bytes=f.size_bytes,
            sha256=f.sha256,
            part_size_bytes=f.part_size_bytes,
            part_count=f.part_count,
            received_parts=parts.get(f.id, []),
            in_use=f.id in used,
            inline=BY_EXTENSION[f.extension].inline if f.extension in BY_EXTENSION else False,
            created_by_name=names.get(f.created_by) if f.created_by else None,
            created_at=f.created_at,
            completed_at=f.completed_at,
        )
        for f in files
    ]


# ----------------------------------------------------------------------------- upload
@router.post(
    "/courses/{course_id}/files",
    response_model=Envelope[FileOut],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(write_rate_limit)],
    summary="Start an upload (declare the file); then send its parts",
)
async def declare_file(
    course_id: uuid.UUID,
    request: Request,
    body: FileDeclareIn,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    settings: Settings = request.app.state.settings
    try:
        name, extension = clean_filename(body.filename)
        kind = file_type_for(extension)
    except ValueError as exc:
        raise ValidationFailedError(
            str(exc),
            details=[{"field": "filename", "message": str(exc)}],
            code="FILE_TYPE_NOT_ALLOWED",
        ) from exc
    limit = max_bytes(settings, kind.category)
    if body.size_bytes > limit:
        raise BusinessRuleError(
            f"{kind.category.capitalize()} files can be at most {limit // (1024 * 1024)} MB.",
            code="FILE_TOO_LARGE",
        )
    await limits.ensure_upload(ctx.db, ctx.tenant_id, ctx.user_type, body.size_bytes)  # plan limits
    storage = storage_for(request)
    await _purge_stale(ctx, storage, course_id)

    part_size = settings.lms_upload_part_mb * 1024 * 1024
    file_id = uuid.uuid4()
    file = ContentFile(
        id=file_id,
        tenant_id=ctx.tenant_id,
        course_id=course_id,
        storage_backend=settings.storage_backend,
        storage_key=file_key(ctx.tenant_id, file_id),
        original_filename=name,
        extension=extension,
        category=kind.category,
        content_type=kind.content_type,
        declared_size_bytes=body.size_bytes,
        part_size_bytes=part_size,
        part_count=max(1, math.ceil(body.size_bytes / part_size)),
        status="pending",
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(file)
    await ctx.db.flush()
    await ctx.db.refresh(file)
    payload = ok((await file_out(ctx, [file]))[0])
    await ctx.db.commit()
    return payload


@router.put(
    "/courses/{course_id}/files/{file_id}/parts/{part_number}",
    response_model=Envelope[PartOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Upload one part (raw bytes, at most the part size); resend to retry",
)
async def upload_part(
    course_id: uuid.UUID,
    file_id: uuid.UUID,
    part_number: int,
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    file = await _load_file(ctx, course_id, file_id, lock=True)
    if file.status != "pending":
        raise ConflictError("This upload is already complete.", code="UPLOAD_COMPLETE")
    if not 1 <= part_number <= file.part_count:
        raise ValidationFailedError(
            "Invalid part number",
            details=[{"field": "partNumber", "message": f"Use 1-{file.part_count}"}],
        )
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > file.part_size_bytes:
        raise BusinessRuleError("The part is larger than the part size", code="PART_TOO_LARGE")
    expected = request.headers.get("x-part-sha256")

    storage = storage_for(request)
    key = part_key(ctx.tenant_id, file.id, part_number)
    tenant_id, fid = ctx.tenant_id, file.id
    part_size_cap = file.part_size_bytes
    try:
        size, digest = await storage.put_stream(key, request.stream(), max_bytes=part_size_cap)
    except StorageLimitExceeded as exc:
        raise BusinessRuleError(
            "The part is larger than the part size", code="PART_TOO_LARGE"
        ) from exc
    if size == 0:
        await storage.delete(key)
        raise ValidationFailedError("The part is empty")
    if expected is not None and expected.lower() != digest:
        await storage.delete(key)
        raise BusinessRuleError(
            "The part was corrupted in transit (checksum mismatch). Send it again.",
            code="PART_CHECKSUM_MISMATCH",
        )
    await ctx.db.execute(
        delete(ContentFilePart).where(
            ContentFilePart.file_id == fid, ContentFilePart.part_number == part_number
        )
    )
    ctx.db.add(
        ContentFilePart(
            tenant_id=tenant_id,
            file_id=fid,
            part_number=part_number,
            size_bytes=size,
            sha256=digest,
        )
    )
    await ctx.db.flush()
    count = int(
        (
            await ctx.db.execute(
                select(func.count())
                .select_from(ContentFilePart)
                .where(ContentFilePart.file_id == fid)
            )
        ).scalar_one()
    )
    payload = ok(
        PartOut(part_number=part_number, size_bytes=size, sha256=digest, received_parts=count)
    )
    await ctx.db.commit()
    return payload


@router.post(
    "/courses/{course_id}/files/{file_id}/complete",
    response_model=Envelope[FileOut],
    dependencies=[Depends(write_rate_limit)],
    summary="Finish the upload: verify, assemble and validate the file",
)
async def complete_file(
    course_id: uuid.UUID,
    file_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    file = await _load_file(ctx, course_id, file_id, lock=True)
    if file.status != "pending":
        raise ConflictError("This upload is already complete.", code="UPLOAD_COMPLETE")
    parts = list(
        (
            await ctx.db.execute(
                select(ContentFilePart)
                .where(ContentFilePart.file_id == file.id)
                .order_by(ContentFilePart.part_number)
            )
        )
        .scalars()
        .all()
    )
    numbers = [p.part_number for p in parts]
    missing = [n for n in range(1, file.part_count + 1) if n not in numbers]
    if missing:
        raise ConflictError(
            f"Parts are missing: {', '.join(map(str, missing[:20]))}", code="PARTS_MISSING"
        )
    if sum(p.size_bytes for p in parts) != file.declared_size_bytes or any(
        p.size_bytes != file.part_size_bytes for p in parts[:-1]
    ):
        raise BusinessRuleError(
            "The uploaded size does not match the declared size.", code="SIZE_MISMATCH"
        )

    storage = storage_for(request)
    final_key = file.storage_key
    try:
        size, digest = await storage.compose(
            final_key, [part_key(ctx.tenant_id, file.id, n) for n in numbers]
        )
    except FileNotFoundError as exc:
        raise ConflictError(
            "An uploaded part is missing on the server.", code="PARTS_MISSING"
        ) from exc

    async def reject(reason: str, code: str) -> None:
        await storage.delete(final_key)
        await _drop_parts(ctx, storage, file, numbers)
        file.status = "deleted"
        file.deleted_at = datetime.now(UTC)
        await ctx.db.commit()
        raise BusinessRuleError(reason, code=code)

    if size != file.declared_size_bytes:
        await reject("The uploaded size does not match the declared size.", "SIZE_MISMATCH")
    head = bytearray()
    async for block in storage.iter_range(final_key, 0, min(size, SNIFF_BYTES) - 1):
        head.extend(block)
    if not file_type_for(file.extension).matches(bytes(head)):
        await reject(
            f"The file content does not look like a .{file.extension} file.", "FILE_TYPE_MISMATCH"
        )

    file.status = "ready"
    file.size_bytes = size
    file.sha256 = digest
    file.completed_at = datetime.now(UTC)
    file.version += 1
    file.updated_by = ctx.user_id
    await _drop_parts(ctx, storage, file, numbers)
    await ctx.db.flush()
    await ctx.db.refresh(file)
    await audit(
        ctx,
        "lms.file.uploaded",
        "content_file",
        file.id,
        {
            "courseId": str(course_id),
            "category": file.category,
            "extension": file.extension,
            "sizeBytes": size,
        },
    )
    payload = ok((await file_out(ctx, [file]))[0])
    await ctx.db.commit()
    return payload


# ----------------------------------------------------------------------------- read / delete
@router.get(
    "/courses/{course_id}/files",
    response_model=Envelope[list[FileOut]],
    summary="Files uploaded to a course",
)
async def list_files(
    course_id: uuid.UUID,
    category: str | None = None,
    include_pending: bool = Query(default=False, alias="includePending"),
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    stmt = select(ContentFile).where(
        ContentFile.course_id == course_id,
        ContentFile.status.in_(("ready", "pending") if include_pending else ("ready",)),
    )
    if category:
        stmt = stmt.where(ContentFile.category == category)
    # Students' submitted work is not part of the course library (it is reached through the
    # assignment's submissions, with the student scope applied).
    stmt = stmt.where(
        ContentFile.id.not_in(select(AssignmentSubmissionFile.file_id)),
        or_(
            ContentFile.created_by.is_(None),
            ContentFile.created_by.not_in(select(StudentProfile.user_id)),
        ),
    )
    rows = (await ctx.db.execute(stmt.order_by(ContentFile.created_at.desc()).limit(500))).scalars()
    return ok(await file_out(ctx, list(rows)))


@router.get(
    "/courses/{course_id}/files/{file_id}",
    response_model=Envelope[FileOut],
    summary="One file (also the progress of an unfinished upload, for resuming)",
)
async def get_file(
    course_id: uuid.UUID,
    file_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    await course_for(ctx, course_id, P.COURSE_VIEW)
    file = await _load_file(ctx, course_id, file_id)
    return ok((await file_out(ctx, [file]))[0])


@router.delete(
    "/courses/{course_id}/files/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(write_rate_limit)],
    summary="Delete a file, or abandon an unfinished upload (a file in use is refused)",
)
async def delete_file(
    course_id: uuid.UUID,
    file_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CONTENT_MANAGE)),
) -> Response:
    await course_for(ctx, course_id, P.COURSE_CONTENT_MANAGE, write=True, lock="share")
    file = await _load_file(ctx, course_id, file_id, lock=True)
    used = (
        await ctx.db.execute(
            select(func.count())
            .select_from(CourseLessonResource)
            .where(CourseLessonResource.file_id == file.id)
        )
    ).scalar_one()
    if not used:
        used = (
            await ctx.db.execute(
                select(func.count())
                .select_from(AssignmentResource)
                .where(AssignmentResource.file_id == file.id)
            )
        ).scalar_one()
    if used:
        raise ConflictError(
            "This file is attached to lesson content or an assignment (draft, published or history). "
            "Remove it from every lesson revision first, or keep it.",
            code="IN_USE",
        )
    storage = storage_for(request)
    was = file.status
    if was == "pending":
        await _drop_parts(ctx, storage, file, await _received(ctx, file.id))
    else:
        await storage.delete(file.storage_key)
    file.status = "deleted"
    file.deleted_at = datetime.now(UTC)
    file.updated_by = ctx.user_id
    await audit(
        ctx,
        "lms.file.deleted",
        "content_file",
        file.id,
        {"courseId": str(course_id), "wasStatus": was, "category": file.category},
    )
    await ctx.db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ----------------------------------------------------------------------------- signed access
async def prepare_preview(request: Request, file: ContentFile) -> None:
    """Convert an Office/text file to its cached PDF (no-op when cached); other types have none."""
    from app.modules.lms.previews import PREVIEW_EXTENSIONS, ensure_preview

    if file.extension not in PREVIEW_EXTENSIONS:
        raise NotFoundError("This file type has no preview")
    await ensure_preview(
        storage_for(request),
        tenant_id=file.tenant_id,
        file_id=file.id,
        source_key=file.storage_key,
        extension=file.extension,
    )


def signed_url(
    ctx: AuthContext, settings: Settings, file: ContentFile, purpose: str
) -> tuple[str, datetime]:
    token, expires = create_file_token(
        settings,
        tenant_id=ctx.tenant_id,
        user_id=ctx.user_id,
        membership_id=ctx.membership_id,
        session_id=ctx.session_id,
        file_id=file.id,
        purpose=purpose,  # type: ignore[arg-type]
    )
    return f"{settings.api_prefix}/files/{file.id}/content?token={quote(token)}", expires


def access_out(
    url: str, expires: datetime, file: ContentFile, purpose: str, inline: bool
) -> FileAccessOut:
    return FileAccessOut(
        url=url,
        expires_at=expires,
        purpose=purpose,
        inline=inline,
        content_type=file.content_type,
        filename=file.original_filename,
        size_bytes=file.size_bytes,
    )


@router.post(
    "/courses/{course_id}/files/{file_id}/access",
    response_model=Envelope[FileAccessOut],
    summary="A short-lived signed URL to view or download a file (staff)",
)
async def staff_file_access(
    course_id: uuid.UUID,
    file_id: uuid.UUID,
    request: Request,
    body: FileAccessIn | None = None,
    ctx: AuthContext = Depends(require_permission(P.COURSE_VIEW)),
) -> dict[str, Any]:
    from app.modules.lms.filetypes import BY_EXTENSION

    await course_for(ctx, course_id, P.COURSE_VIEW)
    file = await _load_file(ctx, course_id, file_id)
    if file.status != "ready":
        raise NotFoundError("File not found")
    from app.modules.lms.coursework_rules import staff_submission_file_allowed

    if await staff_submission_file_allowed(ctx, file) is False:  # submitted work: scope applies
        raise NotFoundError("File not found")
    purpose = (body or FileAccessIn()).purpose
    settings: Settings = request.app.state.settings
    if purpose == "preview":
        await prepare_preview(request, file)
    url, expires = signed_url(ctx, settings, file, purpose)
    inline = purpose in ("view", "preview") and (
        purpose == "preview" or BY_EXTENSION[file.extension].inline
    )
    return ok(access_out(url, expires, file, purpose, inline))


# sha256 helper kept for tests that verify stored files
def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

"""Serving learning-resource bytes, and the guarded student view of published lessons.

* ``GET /files/{id}/content?token=...``: the ONLY route that serves bytes. The signed token (see
  ``file_tokens``) identifies the user, session and file; the tenant must equal the host's tenant;
  membership, session and live authorisation are re-checked on every request (also on every Range
  request of a video), so revoked access stops working at once. Responses support single byte
  ranges (206/416, ``If-Range``, ETag = sha256) so videos can seek, and are never cached.
* Students (``/learn/...``) only ever see PUBLISHED revisions of PUBLISHED courses, modules,
  sections and lessons. This is the temporary access rule of Sprint 1C: any ACTIVE student of the
  institution qualifies. Sprint 1D replaces ``student_may_see_course`` with real assignments /
  eligibility; everything else here already goes through it.
"""

import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    build_auth_context,
    get_request_meta,
    get_settings_dep,
)
from app.authz.context import AuthContext
from app.authz.dependencies import public_endpoint, require_permission
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.config import Settings
from app.core.errors import NotFoundError, ServiceUnavailableError
from app.core.responses import Envelope, ok
from app.db.tenant_context import bind_tenant
from app.modules.audit.service import RequestMeta
from app.modules.auth.tokens import AccessClaims
from app.modules.lms.coursework_rules import (
    staff_submission_file_allowed,
    student_assignment_file_rule,
)
from app.modules.lms.file_tokens import FileClaims, decode_file_token
from app.modules.lms.files import access_out, prepare_preview, signed_url, storage_for
from app.modules.lms.filetypes import BY_EXTENSION, content_disposition
from app.modules.lms.learning_rules import (
    active_student_id,
    lesson_completed,
    record_lesson_access,
    student_may_see_course,
)
from app.modules.lms.models import (
    ContentFile,
    Course,
    CourseLesson,
    CourseLessonResource,
    CourseLessonRevision,
    CourseModule,
    CourseSection,
)
from app.modules.lms.previews import preview_key
from app.modules.lms.schemas import FileAccessIn, FileAccessOut, LearnLessonOut
from app.modules.lms.serializers import load_resources
from app.modules.tenants.models import Tenant
from app.modules.tenants.resolver import TenantInfo, _to_info, resolve_tenant

router = APIRouter(tags=["lms-file-access"])


# ----------------------------------------------------------------------------- signed-URL context
def get_file_claims(
    token: str = Query(min_length=20, max_length=2000),
    settings: Settings = Depends(get_settings_dep),
) -> FileClaims:
    return decode_file_token(settings, token)


async def get_file_tenant(
    request: Request,
    claims: FileClaims = Depends(get_file_claims),
    settings: Settings = Depends(get_settings_dep),
) -> TenantInfo:
    async with request.app.state.session_factory() as session:
        try:
            return await resolve_tenant(session, request, settings)
        except NotFoundError:
            # Browser media elements (<video>, <img>), PDF.js, and direct download links do not send
            # X-Tenant-Slug headers. In development/local environments (or when dev headers are permitted),
            # resolve the tenant from the cryptographically verified signed token claims.
            if not settings.is_production or settings.dev_tenant_header_enabled:
                tenant = await session.scalar(
                    select(Tenant).where(Tenant.id == claims.tenant_id, Tenant.status == "active")
                )
                if tenant is not None:
                    return _to_info(tenant)
            raise


async def get_file_db(
    request: Request,
    tenant: TenantInfo = Depends(get_file_tenant),
    claims: FileClaims = Depends(get_file_claims),
) -> AsyncIterator[AsyncSession]:
    async with request.app.state.session_factory() as session:
        await bind_tenant(session, tenant.id, claims.user_id)
        try:
            yield session
        finally:
            if session.in_transaction():
                await session.rollback()


async def get_file_context(
    request: Request,
    tenant: TenantInfo = Depends(get_file_tenant),
    claims: FileClaims = Depends(get_file_claims),
    db: AsyncSession = Depends(get_file_db),
    settings: Settings = Depends(get_settings_dep),
    meta: RequestMeta = Depends(get_request_meta),
) -> AuthContext:
    """The same checks as a bearer request (tenant, membership, session, account state)."""
    as_access = AccessClaims(
        user_id=claims.user_id,
        tenant_id=claims.tenant_id,
        membership_id=claims.membership_id,
        session_id=claims.session_id,
        user_type="file",
    )
    return await build_auth_context(request, tenant, as_access, db, settings, meta)


async def _published_chain(
    ctx: AuthContext, lesson_id: uuid.UUID
) -> tuple[Course, CourseLesson, CourseLessonRevision] | None:
    row = (
        await ctx.db.execute(
            select(Course, CourseLesson, CourseLessonRevision)
            .join(CourseLesson, CourseLesson.course_id == Course.id)
            .join(CourseModule, CourseModule.id == CourseLesson.module_id)
            .join(
                CourseLessonRevision, CourseLessonRevision.id == CourseLesson.published_revision_id
            )
            .outerjoin(CourseSection, CourseSection.id == CourseLesson.section_id)
            .where(
                CourseLesson.id == lesson_id,
                CourseLesson.is_published.is_(True),
                CourseModule.is_published.is_(True),
                (CourseLesson.section_id.is_(None)) | (CourseSection.is_published.is_(True)),
                CourseLessonRevision.state == "published",
            )
        )
    ).first()
    if row is None:
        return None
    course, lesson, revision = row
    if not await student_may_see_course(ctx, course):
        return None
    return course, lesson, revision


async def student_file_rule(
    ctx: AuthContext, file: ContentFile, *, preview: bool = False
) -> tuple[bool, bool]:
    """(may open it in the browser, may download it) for a student: the file must be used by the
    published revision of a visible lesson. Documents that are not displayable inline (Office files)
    are only reachable when the resource is marked downloadable."""
    rows = (
        await ctx.db.execute(
            select(CourseLessonResource.is_downloadable, CourseLesson.id)
            .join(
                CourseLessonRevision,
                CourseLessonRevision.id == CourseLessonResource.revision_id,
            )
            .join(CourseLesson, CourseLesson.published_revision_id == CourseLessonRevision.id)
            .where(CourseLessonResource.file_id == file.id)
        )
    ).all()
    allowed = downloadable = False
    for is_downloadable, lesson_id in rows:
        if await _published_chain(ctx, lesson_id) is not None:
            allowed = True
            downloadable = downloadable or bool(is_downloadable)
    inline = BY_EXTENSION[file.extension].inline if file.extension in BY_EXTENSION else False
    inline = inline or preview  # reading a converted preview is not a download
    if not allowed and await student_assignment_file_rule(ctx, file):
        return True, True  # assignment reference file, or the student's own submitted file
    return allowed and (inline or downloadable), allowed and downloadable


async def _ready_file(ctx: AuthContext, file_id: uuid.UUID) -> ContentFile:
    file = (
        await ctx.db.execute(
            select(ContentFile).where(ContentFile.id == file_id, ContentFile.status == "ready")
        )
    ).scalar_one_or_none()
    if file is None:
        raise NotFoundError("File not found")
    return file


# ----------------------------------------------------------------------------- byte serving
def _parse_range(header: str, size: int) -> tuple[int, int] | None:
    """A single ``bytes=a-b`` range. Returns None when the header is not a usable single range
    (the whole file is sent) and raises ValueError when it is unsatisfiable (416)."""
    unit, _, spec = header.partition("=")
    if unit.strip().lower() != "bytes" or "," in spec:
        return None
    first, _, last = spec.strip().partition("-")
    if first == "":  # suffix range: the last N bytes
        if not last.isdigit() or int(last) == 0:
            return None
        return max(size - int(last), 0), size - 1
    if not first.isdigit() or (last != "" and not last.isdigit()):
        return None
    start = int(first)
    end = int(last) if last != "" else size - 1
    if start >= size or end < start:
        raise ValueError("unsatisfiable")
    return start, min(end, size - 1)


async def _require_intact(storage: Any, key: str, size: int, start: int, end: int) -> None:
    """Refuse cleanly, BEFORE any header is sent, when the stored bytes are gone or damaged.

    A missing object is 404 ``FILE_CONTENT_MISSING``; a size that differs from the recorded one, or (PostgreSQL
    storage) a missing chunk inside the requested range, is 503 ``FILE_CONTENT_DAMAGED``. Neither exposes storage
    details, and the signed URL stays valid for the other, healthy files."""
    try:
        if await storage.size(key) != size:
            raise ServiceUnavailableError(
                "This file is temporarily unavailable.", code="FILE_CONTENT_DAMAGED"
            )
        check = getattr(storage, "range_complete", None)
        if check is not None and not await check(key, start, end):
            raise ServiceUnavailableError(
                "This file is temporarily unavailable.", code="FILE_CONTENT_DAMAGED"
            )
    except FileNotFoundError:
        raise NotFoundError(
            "This file's content is not available.", code="FILE_CONTENT_MISSING"
        ) from None


@router.get(
    "/files/{file_id}/content",
    dependencies=[Depends(public_endpoint)],  # authenticated by the signed token + live checks
    summary="Stream a learning resource (signed URL; supports Range)",
    response_class=Response,
)
async def file_content(
    file_id: uuid.UUID,
    request: Request,
    claims: FileClaims = Depends(get_file_claims),
    ctx: AuthContext = Depends(get_file_context),
) -> Response:
    if claims.file_id != file_id:
        raise NotFoundError("File not found")
    file = await _ready_file(ctx, file_id)
    allowed = True
    if ctx.user_type == "student":
        may_view, may_download = await student_file_rule(
            ctx, file, preview=claims.purpose == "preview"
        )
        allowed = may_download if claims.purpose == "download" else may_view
    else:
        await ctx.authz.authorize(P.COURSE_VIEW, ResourceRef("course", file.course_id))
        allowed = await staff_submission_file_allowed(ctx, file) is not False
    if not allowed:
        raise NotFoundError("File not found")

    kind = BY_EXTENSION[file.extension]
    size = int(file.size_bytes or 0)
    key, etag = file.storage_key, f'"{file.sha256}"'
    name, content_type = file.original_filename, file.content_type
    inline = claims.purpose == "view" and kind.inline
    storage = storage_for(request)
    as_pdf = kind.extension == "pdf"
    if claims.purpose == "preview":
        # the converted PDF of an Office/text file (made when the URL was issued)
        key, etag = preview_key(file.tenant_id, file.id), f'"{file.sha256}-pdf"'
        if not await storage.exists(key):
            raise NotFoundError("File not found")
        size = await storage.size(key)
        name, content_type = name.rsplit(".", 1)[0] + ".pdf", "application/pdf"
        inline = as_pdf = True
    # Authorisation is done: end the transaction so a long stream does not hold a pooled connection.
    await ctx.db.rollback()

    headers = {
        "Accept-Ranges": "bytes",
        "ETag": etag,
        "Content-Disposition": content_disposition(name, inline=inline),
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
        "Cross-Origin-Resource-Policy": "same-site",
        "Content-Security-Policy": (
            "default-src 'none'; frame-ancestors 'none'"
            if as_pdf or kind.category in ("video", "image")
            else "default-src 'none'; frame-ancestors 'none'; sandbox"
        ),
    }
    start, end, code = 0, size - 1, status.HTTP_200_OK
    range_header = request.headers.get("range")
    if range_header and request.headers.get("if-range", etag) == etag:
        try:
            parsed = _parse_range(range_header, size)
        except ValueError:
            return Response(
                status_code=416,
                headers={**headers, "Content-Range": f"bytes */{size}"},
            )
        if parsed is not None:
            start, end = parsed
            code = status.HTTP_206_PARTIAL_CONTENT
            headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    headers["Content-Length"] = str(end - start + 1)
    await _require_intact(storage, key, size, start, end)
    return StreamingResponse(
        storage.iter_range(key, start, end),
        status_code=code,
        media_type=content_type,
        headers=headers,
    )


# ----------------------------------------------------------------------------- student API
@router.get(
    "/learn/courses/{course_id}/lessons/{lesson_id}",
    response_model=Envelope[LearnLessonOut],
    summary="A published lesson as a learner sees it (published revision only)",
)
async def learn_lesson(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    chain = await _published_chain(ctx, lesson_id)
    if chain is None or chain[0].id != course_id:
        raise NotFoundError("Lesson not found")
    _course, lesson, revision = chain
    resources = (await load_resources(ctx, [revision.id])).get(revision.id, [])
    out = LearnLessonOut(
        id=lesson.id,
        course_id=lesson.course_id,
        title=revision.title,
        lesson_type=revision.lesson_type,
        body_markdown=revision.body_markdown,
        duration_minutes=revision.duration_minutes,
        is_required=lesson.is_required,
        completed=await lesson_completed(ctx, lesson.id),
        resources=[r for r in resources if r.kind == "link" or r.file_status == "ready"],
    )
    # Visibility and enrolment were verified by _published_chain: only now is the open recorded.
    student_id = await active_student_id(ctx)
    if student_id is not None:
        await record_lesson_access(ctx, student_id, lesson.id)
    return ok(out)


@router.post(
    "/learn/files/{file_id}/access",
    response_model=Envelope[FileAccessOut],
    summary="A short-lived signed URL for a file of a published lesson (learners)",
)
async def learn_file_access(
    file_id: uuid.UUID,
    request: Request,
    body: FileAccessIn | None = None,
    ctx: AuthContext = Depends(require_permission(P.LMS_LEARNING_ACCESS)),
) -> dict[str, Any]:
    file = await _ready_file(ctx, file_id)
    purpose = (body or FileAccessIn()).purpose
    may_view = may_download = False
    if ctx.user_type == "student":
        may_view, may_download = await student_file_rule(ctx, file, preview=purpose == "preview")
    if not (may_download if purpose == "download" else may_view):
        raise NotFoundError("File not found")
    settings: Settings = request.app.state.settings
    if purpose == "preview":
        await prepare_preview(request, file)
    url, expires = signed_url(ctx, settings, file, purpose)
    inline = purpose == "preview" or (purpose == "view" and BY_EXTENSION[file.extension].inline)
    return ok(access_out(url, expires, file, purpose, inline))

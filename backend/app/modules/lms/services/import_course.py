"""Course import (Phase 2 step 3): ``ready -> importing -> completed | failed``.

``run_import`` is request-independent. A worker builds a ``JobAuthorization`` for the package owner
(``workers/imports.py``, with a ``BulkAuditCollector``) and calls it. Nothing here parses a ZIP for
content: the manifest and files come from the validated STAGING area written by
``import_validation`` (nothing is read from the original ZIP except its central directory, to map
manifest paths to the exact archive paths that were staged).

Flow
1. claim: row lock, ``ready`` (or a stale ``importing``) -> ``importing``, COMMITTED;
2. load ``staging/files/manifest.json``, check its SHA-256 against ``manifest_sha256`` recorded at
   validation and parse it again (same rules as validation);
3. a stale claim means an earlier run died: the partial draft course it recorded is discarded first;
4. create the course (``services.courses.create_course``) and record its id in the report in the
   SAME transaction, then the tree in manifest order with the existing services
   (``create_module`` / ``create_section`` / ``create_lesson`` / ``save_draft``). Resources are
   registered as ``content_files`` rows by copying the staged object to the normal course-file key;
5. every ``CHUNK_LESSONS`` lessons: heartbeat + COMMIT, then ``job.revalidate()``;
6. completion (one transaction): status ``completed``, the report, and the ONE summary audit row +
   outbox event (``BulkAuditCollector``). Staging is purged afterwards (best effort).

Failure: everything uncommitted is rolled back, the partial course THIS import created is deleted
(only a draft course created by the importer, recorded in the report, without published content;
nothing else is touched), the package becomes ``failed`` with a stable code and one failure audit
row. Retryable codes may be started again; the retry begins from scratch, so no duplicate content
can exist.

Never done here: publishing, role/permission changes, creating categories/departments/campuses,
interpreting ``extensions``, executing or rendering imported content.
"""

import hashlib
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.errors import (
    AppError,
    ConflictError,
    ForbiddenError,
    TenantError,
)
from app.core.logging import get_logger
from app.core.storage import ObjectStorage, StorageLimitExceeded
from app.entitlements import limits
from app.modules.audit.bulk import BulkAuditCollector
from app.modules.crud.toolkit import audit
from app.modules.lms.content_rules import clean_markdown
from app.modules.lms.files import file_key
from app.modules.lms.filetypes import SNIFF_BYTES, clean_filename, file_type_for, max_bytes
from app.modules.lms.import_format import (
    MANIFEST_NAME,
    LessonM,
    Manifest,
    all_lessons,
    declared_file_paths,
    parse_manifest,
)
from app.modules.lms.markdown_images import (
    FILE_SCHEME,
    ImageRef,
    ImageRefError,
    base_dir_of,
    resolve_image_path,
    rewrite_images,
)
from app.modules.lms.models import (
    ContentFile,
    ContentImport,
    Course,
    CourseCategory,
    CourseLesson,
)
from app.modules.lms.schemas import (
    CourseCreate,
    DraftIn,
    LessonCreate,
    ModuleCreate,
    ResourceIn,
    SectionCreate,
)
from app.modules.lms.services import courses as course_service
from app.modules.lms.services import dataset_runs
from app.modules.lms.services import import_packages as packages
from app.modules.lms.services import lessons as lesson_service
from app.modules.lms.services import revisions as revision_service
from app.modules.lms.services import structure as structure_service
from app.modules.lms.services.import_validation import purge_staging, staged_key
from app.modules.lms.services.job_context import JobAuthorization
from app.modules.lms.services.zip_reader import (
    Issue,
    ZipEntry,
    ZipLimits,
    ZipRejected,
    inspect_archive,
    normalize_entry_path,
    read_range,
)

logger = get_logger(__name__)

STALE_AFTER = timedelta(minutes=30)  # an 'importing' claim without a heartbeat for this long
CHUNK_LESSONS = 20
# Also checkpoint when this long passed since the last commit (a chunk of large file copies must
# not outlive STALE_AFTER without a heartbeat).
HEARTBEAT_SECONDS = 300.0
MAX_MESSAGE_CHARS = 1500

# Failure codes a user may start again without re-uploading (the package itself is fine).
RETRYABLE_CODES = frozenset(
    {
        "IMPORT_INTERNAL_ERROR",
        "IMPORT_AUTHORIZATION_LOST",
        "IMPORT_STORAGE_ERROR",
        "IMPORT_PERMISSION_DENIED",
        "COURSE_CODE_EXISTS",
    }
)
IMPORT_KEY = "import"  # the import section of ``content_imports.report``


class ImportFailure(Exception):
    """The import cannot continue; ``code`` is stable and shown to the user."""

    def __init__(self, code: str, message: str, where: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.where = where


def _is_stale(row: ContentImport) -> bool:
    updated = row.updated_at
    return updated is not None and datetime.now(UTC) - updated > STALE_AFTER


def can_start_import(row: ContentImport) -> bool:
    """Whether an import job may (re)start for this row."""
    return row.status == "ready" or (row.status == "importing" and _is_stale(row))


def can_retry_import(row: ContentImport) -> bool:
    """A failed IMPORT (not a failed validation) with a retryable code."""
    return (
        row.status == "failed"
        and isinstance(row.report, dict)
        and IMPORT_KEY in row.report
        and row.error_code in RETRYABLE_CODES
    )


def has_staging(row: ContentImport) -> bool:
    """Staged files exist for a validated package that is not yet imported."""
    return row.status == "ready" or (
        row.status == "failed" and isinstance(row.report, dict) and IMPORT_KEY in row.report
    )


def file_id_for(import_id: uuid.UUID, archive_path: str) -> uuid.UUID:
    """Deterministic id of the course file registered from one staged path (so a half-finished
    attempt's copied objects are found and removed, and never accumulate)."""
    return uuid.uuid5(import_id, "file:" + archive_path.casefold())


def with_import(row: ContentImport, **fields: Any) -> dict[str, Any]:
    """New report value: the validation part untouched, the ``import`` section updated."""
    previous = row.report if isinstance(row.report, dict) else {}
    base = {k: v for k, v in previous.items() if k != IMPORT_KEY}
    section = dict(previous.get(IMPORT_KEY) or {})
    section.update(fields)
    return {**base, IMPORT_KEY: section}


def _now() -> str:
    return datetime.now(UTC).isoformat()


# ----------------------------------------------------------------------------- claim
async def _claim(
    job: JobAuthorization, import_id: uuid.UUID
) -> tuple[ContentImport, str | None] | None:
    """``ready`` (or a stale ``importing``) -> ``importing``, COMMITTED. Returns the row and the
    course id recorded by an earlier, dead attempt (to discard), or None when there is nothing to
    do (unknown package, another worker is running it, already finished)."""
    ctx = job.ctx
    try:
        row = await packages.load_package(ctx, import_id, lock=True)
    except AppError:
        return None
    if not can_start_import(row):
        await ctx.db.rollback()
        return None
    previous = (row.report or {}).get(IMPORT_KEY) if isinstance(row.report, dict) else None
    previous = previous if isinstance(previous, dict) else {}
    dead_course = previous.get("courseId") if row.status == "importing" else None
    # an earlier dead attempt's course id stays recorded until it is discarded (run_import), so a
    # crash between the claim and the discard cannot orphan that course
    row.report = with_import(
        row,
        status="importing",
        packageId=str(import_id),
        courseId=dead_course if isinstance(dead_course, str) else None,
        attempt=int(previous.get("attempt", 0)) + 1,
        startedAt=_now(),
        completedAt=None,
        errors=[],
        warnings=[],
    )
    row.status = "importing"
    row.error_code = None
    row.error_message = None
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.commit()
    return row, dead_course if isinstance(dead_course, str) else None


# ----------------------------------------------------------------------------- cleanup
async def discard_partial_course(
    job_ctx: Any,
    course_id: uuid.UUID | None,
    import_id: uuid.UUID,
    extra_keys: list[str],
) -> list[str]:
    """Delete the draft course THIS import created (children and file rows go with it by foreign
    key) and return the storage keys to remove after the commit. A course that is not a draft,
    was not created by the importing user, or already has published content is left alone: it is
    no longer purely the import's.

    ``extra_keys`` are objects an interrupted attempt may have copied without a committed row."""
    db = job_ctx.db
    keys = list(extra_keys)
    if course_id is None:
        return keys
    course = await db.get(Course, course_id, with_for_update=True)
    if course is None:
        return keys
    published = int(
        await db.scalar(
            select(func.count(CourseLesson.id)).where(
                CourseLesson.course_id == course_id,
                CourseLesson.published_revision_id.is_not(None),
            )
        )
        or 0
    )
    if course.status != "draft" or course.created_by != job_ctx.user_id or published:
        logger.warning("import_partial_course_kept", import_id=str(import_id))
        return []
    keys += [
        k
        for k in (
            await db.execute(
                select(ContentFile.storage_key).where(ContentFile.course_id == course_id)
            )
        ).scalars()
    ]
    await course_service.delete_course_tree(db, course)  # lesson tree first (file FK ordering)
    return keys


async def _remove_objects(storage: ObjectStorage, keys: list[str]) -> None:
    for key in keys:
        try:
            await storage.delete(key)
        except Exception:  # noqa: BLE001 - a leftover object is unreachable; never mask the cause
            logger.warning("import_object_cleanup_failed")


async def fail_import(
    job: JobAuthorization | None,
    db: Any,
    storage: ObjectStorage,
    user_id: uuid.UUID,
    import_id: uuid.UUID,
    code: str,
    message: str,
    issues: list[Issue] | None = None,
    object_keys: list[str] | None = None,
) -> None:
    """Persist the failed state: roll back, discard this import's partial course, mark the package
    ``failed`` and write one failure audit row, in one transaction."""
    keys: list[str] = []
    try:
        await db.rollback()
        row = (
            await db.execute(
                select(ContentImport)
                .where(
                    ContentImport.id == import_id,
                    ContentImport.created_by == user_id,
                    ContentImport.status.in_(("ready", "importing")),
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if row is None:
            return
        recorded = ((row.report or {}).get(IMPORT_KEY) or {}).get("courseId")
        course_id = uuid.UUID(recorded) if isinstance(recorded, str) else None
        keys = await discard_partial_course(
            job.ctx if job is not None else _Actor(db, user_id),
            course_id,
            import_id,
            list(object_keys or []),
        )
        row.status = "failed"
        row.error_code = code
        row.error_message = message[:MAX_MESSAGE_CHARS]
        row.report = with_import(
            row,
            status="failed",
            courseId=None,
            completedAt=_now(),
            errors=[i.as_dict() for i in (issues or [Issue(code, message)])][:50],
        )
        row.updated_by = user_id
        row.version += 1
        await db.flush()
        if job is not None:
            await audit(
                job.ctx,
                "lms.import_package.import_failed",
                "content_import",
                import_id,
                {"code": code, "courseDiscarded": course_id is not None},
                reason=code,
                outcome="failed",
            )
        await db.commit()
    except Exception:  # noqa: BLE001 - the original failure is what matters
        logger.exception("import_fail_state_not_saved", import_id=str(import_id))
        await db.rollback()
        return
    await _remove_objects(storage, keys)


@dataclass
class _Actor:
    """Minimal stand-in for the context when a job could not even start (no audit row then)."""

    db: Any
    user_id: uuid.UUID


# ----------------------------------------------------------------------------- the importer
@dataclass
class _Importer:
    job: JobAuthorization
    storage: ObjectStorage
    settings: Settings
    row_id: uuid.UUID
    manifest: Manifest
    entries: dict[str, ZipEntry]
    limits: ZipLimits
    chunk_lessons: int = CHUNK_LESSONS
    course_id: uuid.UUID | None = None
    course_code: str | None = None  # the code the course was created with (see create_course)
    files: dict[str, uuid.UUID] = field(default_factory=dict)
    copied: list[str] = field(default_factory=list)
    modules: dict[str, str] = field(default_factory=dict)
    sections: dict[str, str] = field(default_factory=dict)
    lessons: dict[str, str] = field(default_factory=dict)
    warnings: list[dict[str, Any]] = field(default_factory=list)
    link_count: int = 0
    resource_count: int = 0
    lessons_since_checkpoint: int = 0
    last_beat: float = field(default_factory=time.monotonic)

    @property
    def ctx(self) -> Any:
        return self.job.ctx

    # -- helpers ---------------------------------------------------------------------------
    def staged_object_keys(self) -> list[str]:
        """Keys of every course file this attempt could have copied (deterministic)."""
        tenant_id = self.ctx.tenant_id
        out: list[str] = []
        for _, lesson in all_lessons(self.manifest):
            for resource in lesson.resources:
                if resource.kind == "file" and resource.path:
                    entry = self._entry(resource.path, "resource")
                    out.append(file_key(tenant_id, file_id_for(self.row_id, entry.path)))
        return out

    def _entry(self, raw: str, where: str) -> ZipEntry:
        try:
            path = normalize_entry_path(raw, is_dir=False, limits=self.limits)
        except ValueError as exc:
            raise ImportFailure(
                "IMPORT_STAGING_MISSING", "A referenced file is invalid.", where
            ) from exc
        entry = self.entries.get(path.casefold())
        if entry is None:
            raise ImportFailure("IMPORT_STAGING_MISSING", "A referenced file is not staged.", where)
        return entry

    async def _staged_bytes(self, entry: ZipEntry, where: str) -> bytes:
        key = staged_key(self.ctx.tenant_id, self.row_id, entry.path)
        if not await self.storage.exists(key) or int(await self.storage.size(key)) != entry.size:
            raise ImportFailure("IMPORT_STAGING_MISSING", "A staged file is missing.", where)
        return await self.storage.get(key)

    async def _checkpoint(self) -> None:
        """Heartbeat + commit what was created so far, then re-check authorization."""
        ctx = self.ctx
        row = await packages.load_package(ctx, self.row_id, lock=True)
        if row.status != "importing":
            raise ImportFailure("IMPORT_STATE_CHANGED", "The package was changed while importing.")
        row.version += 1  # bumps updated_at through the trigger: the claim stays fresh
        row.updated_by = ctx.user_id
        await ctx.db.commit()
        await self.job.revalidate()
        self.lessons_since_checkpoint = 0
        self.last_beat = time.monotonic()

    # -- course ----------------------------------------------------------------------------
    async def create_course(self) -> None:
        ctx = self.ctx
        course = self.manifest.course
        category_id: uuid.UUID | None = None
        if course.category_code:
            category_id = (
                (
                    await ctx.db.execute(
                        select(CourseCategory.id).where(
                            func.upper(CourseCategory.code) == course.category_code.strip().upper()
                        )
                    )
                )
                .scalars()
                .first()
            )
            if category_id is None:
                self.warnings.append(
                    {
                        "code": "CATEGORY_NOT_FOUND",
                        "message": "No category with this code exists; the course has no category.",
                        "path": "$.course.categoryCode",
                    }
                )
        package = self.manifest.package
        if package is not None and any(
            (package.title, package.description, package.generator, package.exported_at)
        ):
            self.warnings.append(
                {
                    "code": "PACKAGE_METADATA_NOT_STORED",
                    "message": "Package metadata is recorded in the import report only.",
                    "path": "$.package",
                }
            )
        # A newer dataset version imported as a separate course (Dataset Setup update_copy) carries
        # a server-chosen, already unique code; every other import uses the package's own code.
        code = await dataset_runs.code_override_for_import(ctx.db, self.row_id) or course.code
        self.course_code = code
        try:
            body = CourseCreate(
                title=course.title,
                code=code,
                summary=course.summary,
                description=course.description,
                category_id=category_id,
                learning_objectives=list(course.learning_objectives),
                duration=course.duration,
                thumbnail_url=course.thumbnail_url,
            )
            created = await course_service.create_course(ctx, body)
        except ValidationError as exc:
            raise ImportFailure(
                "IMPORT_INVALID_CONTENT", "The course data is not valid.", "$.course"
            ) from exc
        except ConflictError as exc:
            raise ImportFailure(
                "COURSE_CODE_EXISTS",
                f"A course with code {code!r} already exists.",
                "$.course.code",
            ) from exc
        except ForbiddenError as exc:
            # create_course checks the caller's placement scope: a scoped role (for example a
            # Department Head) must name a department, which a package cannot do.
            raise ImportFailure(
                "IMPORT_PERMISSION_DENIED",
                "Your role cannot create a course without a department or campus.",
                "$.course",
            ) from exc
        except AppError as exc:
            raise ImportFailure("IMPORT_INVALID_CONTENT", exc.message[:300], "$.course") from exc
        self.course_id = created.id  # read BEFORE the commit expires the instance
        row = await packages.load_package(ctx, self.row_id, lock=True)
        row.report = with_import(row, courseId=str(self.course_id))
        row.version += 1
        row.updated_by = ctx.user_id
        await ctx.db.commit()  # the course and its id are recorded atomically
        await self.job.revalidate()

    # -- tree ------------------------------------------------------------------------------
    async def run_tree(self) -> None:
        assert self.course_id is not None
        ctx = self.ctx
        for module in self.manifest.course.modules:
            created = await structure_service.create_module(
                ctx,
                self.course_id,
                ModuleCreate(title=module.title, description=module.description),
            )
            module_id = created.id
            self.modules[module.key] = str(module_id)
            for lesson in module.lessons:
                await self._lesson(module_id, None, lesson, f"module:{module.key}")
            for section in module.sections:
                made = await structure_service.create_section(
                    ctx,
                    self.course_id,
                    module_id,
                    SectionCreate(title=section.title, description=section.description),
                )
                section_id = made.id
                self.sections[section.key] = str(section_id)
                for lesson in section.lessons:
                    await self._lesson(module_id, section_id, lesson, f"section:{section.key}")

    async def _lesson(
        self, module_id: uuid.UUID, section_id: uuid.UUID | None, lesson: LessonM, where: str
    ) -> None:
        assert self.course_id is not None
        ctx = self.ctx
        if self.lessons_since_checkpoint >= self.chunk_lessons or (
            self.lessons_since_checkpoint > 0
            and time.monotonic() - self.last_beat >= HEARTBEAT_SECONDS
        ):
            await self._checkpoint()
        try:
            created = await lesson_service.create_lesson(
                ctx,
                self.course_id,
                LessonCreate(
                    module_id=module_id,
                    section_id=section_id,
                    title=lesson.title,
                    lesson_type=lesson.type,
                ),
            )
            lesson_id = created.id
            draft_id = created.draft_revision_id
            assert draft_id is not None
            draft = await revision_service.get_revision(ctx, lesson_id, draft_id)
            resources: list[ResourceIn] = []
            for resource in lesson.resources:
                self.resource_count += 1
                if resource.kind == "link":
                    self.link_count += 1
                    resources.append(
                        ResourceIn(
                            kind="link",
                            url=resource.url,
                            title=resource.title,
                            is_primary=resource.primary,
                            is_downloadable=resource.downloadable,
                        )
                    )
                    continue
                assert resource.path is not None
                file_id = await self._register_file(resource.path, f"lesson:{lesson.key}")
                resources.append(
                    ResourceIn(
                        kind="file",
                        file_id=file_id,
                        title=resource.title,
                        is_primary=resource.primary,
                        is_downloadable=resource.downloadable,
                    )
                )
            body = DraftIn(
                title=lesson.title,
                lesson_type=lesson.type,
                body_markdown=self._link_images(lesson, await self._body(lesson)),
                duration_minutes=lesson.duration_minutes,
                resources=resources,
                version=draft.version,
            )
            await revision_service.save_draft(ctx, self.course_id, lesson_id, body)
        except ValidationError as exc:
            raise ImportFailure(
                "IMPORT_INVALID_CONTENT", "A lesson is not valid.", f"lesson:{lesson.key}"
            ) from exc
        except (ForbiddenError, TenantError, ImportFailure, StorageLimitExceeded, OSError):
            raise
        except AppError as exc:
            raise ImportFailure(
                "IMPORT_INVALID_CONTENT", exc.message[:300], f"lesson:{lesson.key} ({where})"
            ) from exc
        self.lessons[lesson.key] = str(lesson_id)
        self.lessons_since_checkpoint += 1

    async def _body(self, lesson: LessonM) -> str:
        if lesson.body_markdown is not None:
            return lesson.body_markdown
        if lesson.body_file is None:
            return ""
        entry = self._entry(lesson.body_file, f"lesson:{lesson.key}")
        data = await self._staged_bytes(entry, f"lesson:{lesson.key}")
        try:
            return clean_markdown(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise ImportFailure(
                "IMPORT_INVALID_CONTENT", "A lesson body file is not valid Markdown.", entry.path
            ) from exc

    def _link_images(self, lesson: LessonM, text: str) -> str:
        """Rewrite package image paths to ``lms-file:<file id>``. Validation already guaranteed
        that every reference is one of THIS lesson's file resources; it is checked again here
        because the importer must never trust what an earlier step promised."""
        declared = declared_file_paths(lesson, self.limits)
        base = base_dir_of(lesson.body_file)

        def target(ref: ImageRef) -> str:
            where = f"lesson:{lesson.key}"
            try:
                path = resolve_image_path(ref.dest, base, self.limits).casefold()
            except ImageRefError as exc:
                raise ImportFailure("IMPORT_INVALID_CONTENT", exc.message, where) from exc
            file_id = self.files.get(path) if path in declared else None
            if file_id is None:
                raise ImportFailure(
                    "IMPORT_INVALID_CONTENT",
                    "A lesson image is not one of the lesson's file resources.",
                    where,
                )
            return f"{FILE_SCHEME}{file_id}"

        return rewrite_images(text, target)

    async def _register_file(self, raw_path: str, where: str) -> uuid.UUID:
        """Register one staged file as a course-owned, ``ready`` ``content_files`` row (once per
        distinct file): copy the staged object to the standard course-file key, then insert."""
        assert self.course_id is not None
        entry = self._entry(raw_path, where)
        known = self.files.get(entry.path.casefold())
        if known is not None:
            return known
        ctx = self.ctx
        source = staged_key(ctx.tenant_id, self.row_id, entry.path)
        if not await self.storage.exists(source):
            raise ImportFailure("IMPORT_STAGING_MISSING", "A staged file is missing.", entry.path)
        size = int(await self.storage.size(source))
        if size != entry.size or size <= 0:
            raise ImportFailure(
                "IMPORT_STAGING_MISSING", "A staged file is incomplete.", entry.path
            )
        name, extension = clean_filename(entry.path)
        try:
            kind = file_type_for(extension)
        except ValueError as exc:
            raise ImportFailure(
                "IMPORT_INVALID_CONTENT", "A file type is not allowed.", entry.path
            ) from exc
        head = await read_range(self.storage, source, 0, min(size, SNIFF_BYTES))
        if not kind.matches(head):
            raise ImportFailure(
                "IMPORT_INVALID_CONTENT", "A file does not match its extension.", entry.path
            )
        if size > max_bytes(self.settings, kind.category):
            raise ImportFailure("IMPORT_INVALID_CONTENT", "A file is too large.", entry.path)

        try:  # plan limits: size of one file and total storage
            await limits.ensure_upload(ctx.db, ctx.tenant_id, ctx.user_type, size)
        except AppError as exc:
            raise ImportFailure("PLAN_LIMIT_REACHED", exc.message[:300], entry.path) from exc

        file_id = file_id_for(self.row_id, entry.path)
        target = file_key(ctx.tenant_id, file_id)
        self.copied.append(target)
        written, digest = await self.storage.put_stream(
            target, self.storage.iter_range(source, 0, size - 1), max_bytes=size
        )
        if written != size:
            raise ImportFailure("IMPORT_STORAGE_ERROR", "A file could not be copied.", entry.path)
        part_size = int(self.settings.lms_upload_part_mb) * 1024 * 1024
        ctx.db.add(
            ContentFile(
                id=file_id,
                tenant_id=ctx.tenant_id,
                course_id=self.course_id,
                storage_backend=self.settings.storage_backend,
                storage_key=target,
                original_filename=name,
                extension=extension,
                category=kind.category,
                content_type=kind.content_type,
                declared_size_bytes=size,
                size_bytes=size,
                sha256=digest,
                part_size_bytes=part_size,
                part_count=max(1, -(-size // part_size)),
                status="ready",
                created_by=ctx.user_id,
                updated_by=ctx.user_id,
                completed_at=datetime.now(UTC),
            )
        )
        await ctx.db.flush()
        self.files[entry.path.casefold()] = file_id
        return file_id


# ----------------------------------------------------------------------------- the pipeline
async def _load_manifest(
    storage: ObjectStorage,
    tenant_id: uuid.UUID,
    row: ContentImport,
    limits: ZipLimits,
) -> tuple[Manifest, dict[str, ZipEntry]]:
    if not await packages.package_available(storage, row):
        raise ImportFailure(
            "IMPORT_STAGING_MISSING", "The uploaded package is no longer available."
        )
    try:
        inspection = await inspect_archive(
            storage, row.storage_key, int(row.size_bytes or 0), limits
        )
    except ZipRejected as exc:
        raise ImportFailure(
            "IMPORT_STAGING_MISSING", "The uploaded package cannot be read."
        ) from exc
    entries = {e.path.casefold(): e for e in inspection.files}
    manifest_entry = entries.get(MANIFEST_NAME)
    if manifest_entry is None:
        raise ImportFailure("IMPORT_STAGING_MISSING", "The staged manifest is missing.")
    key = staged_key(tenant_id, row.id, manifest_entry.path)
    if not await storage.exists(key):
        raise ImportFailure("IMPORT_STAGING_MISSING", "The staged manifest is missing.")
    raw = await storage.get(key)
    if row.manifest_sha256 is None or hashlib.sha256(raw).hexdigest() != row.manifest_sha256:
        raise ImportFailure(
            "IMPORT_STAGING_MISSING", "The staged manifest does not match the validated one."
        )
    manifest, issues = parse_manifest(raw)
    if manifest is None:
        raise ImportFailure(
            "IMPORT_INVALID_CONTENT", issues[0].message if issues else "The manifest is not valid."
        )
    return manifest, entries


def _counts(importer: _Importer) -> dict[str, int]:
    return {
        "modules": len(importer.modules),
        "sections": len(importer.sections),
        "lessons": len(importer.lessons),
        "resources": importer.resource_count,
        "files": len(importer.files),
        "links": importer.link_count,
    }


async def run_import(
    job: JobAuthorization,
    storage: ObjectStorage,
    settings: Settings,
    import_id: uuid.UUID,
    limits: ZipLimits,
    *,
    chunk_lessons: int = CHUNK_LESSONS,
) -> ContentImport | None:
    """Import one validated package for the job's user. See the module docstring."""
    ctx = job.ctx
    if ctx.audit_collector is None:
        ctx.audit_collector = BulkAuditCollector(import_id)
    claimed = await _claim(job, import_id)
    if claimed is None:
        return None
    row, dead_course = claimed
    tenant_id, user_id = ctx.tenant_id, ctx.user_id
    importer: _Importer | None = None
    object_keys: list[str] = []
    try:
        await job.revalidate()
        manifest, entries = await _load_manifest(storage, tenant_id, row, limits)
        importer = _Importer(
            job, storage, settings, import_id, manifest, entries, limits, chunk_lessons
        )
        object_keys = importer.staged_object_keys()
        if dead_course is not None:  # an earlier attempt died: remove what it left, then restart
            leftovers = await discard_partial_course(
                ctx, uuid.UUID(dead_course), import_id, object_keys
            )
            row.report = with_import(row, courseId=None)
            row.version += 1
            await ctx.db.commit()
            await _remove_objects(storage, leftovers)
            await job.revalidate()
        await importer.create_course()
        await importer.run_tree()
        await importer._checkpoint()  # noqa: SLF001 - last heartbeat + revalidation before finishing
        done = await _complete(job, importer)
        await purge_staging(storage, tenant_id, import_id, done, limits)
        logger.info(
            "import_course_completed",
            import_id=str(import_id),
            lessons=len(importer.lessons),
            revalidations=job.revalidations,
        )
        return done
    except ImportFailure as exc:
        await fail_import(
            job,
            ctx.db,
            storage,
            user_id,
            import_id,
            exc.code,
            exc.message,
            [Issue(exc.code, exc.message, exc.where)],
            object_keys,
        )
    except (ForbiddenError, TenantError):
        await fail_import(
            job,
            ctx.db,
            storage,
            user_id,
            import_id,
            "IMPORT_AUTHORIZATION_LOST",
            "The importing user or institution is no longer allowed to import.",
            None,
            object_keys,
        )
    except (StorageLimitExceeded, OSError):
        await fail_import(
            job,
            ctx.db,
            storage,
            user_id,
            import_id,
            "IMPORT_STORAGE_ERROR",
            "A file could not be read or written. Try again later.",
            None,
            object_keys,
        )
    except Exception:  # noqa: BLE001 - no internal detail is stored or shown
        logger.exception("import_course_error", import_id=str(import_id))
        await fail_import(
            job,
            ctx.db,
            storage,
            user_id,
            import_id,
            "IMPORT_INTERNAL_ERROR",
            "The import failed because of an internal error. Try again later.",
            None,
            object_keys,
        )
    return None


async def _complete(job: JobAuthorization, importer: _Importer) -> ContentImport:
    """One transaction: ``completed``, the report and the ONE success audit row + outbox event."""
    ctx = job.ctx
    assert importer.course_id is not None
    collector = ctx.audit_collector
    assert collector is not None
    row = await packages.load_package(ctx, importer.row_id, lock=True)
    if row.status != "importing":
        raise ImportFailure("IMPORT_STATE_CHANGED", "The package was changed while importing.")
    counts = _counts(importer)
    course = importer.manifest.course
    package = importer.manifest.package
    row.status = "completed"
    row.error_code = None
    row.error_message = None
    row.report = with_import(
        row,
        status="completed",
        courseId=str(importer.course_id),
        courseCode=(importer.course_code or course.code).strip().upper(),
        courseStatus="draft",
        counts=counts,
        warnings=importer.warnings,
        errors=[],
        completedAt=_now(),
        idMap={
            "modules": importer.modules,
            "sections": importer.sections,
            "lessons": importer.lessons,
        },
        sourcePackage=(
            package.model_dump(mode="json", by_alias=True, exclude_none=True) if package else None
        ),
        manifestSha256=row.manifest_sha256,
    )
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.flush()
    await collector.flush_summary(
        ctx.db,
        tenant_id=ctx.tenant_id,
        actor_user_id=ctx.user_id,
        meta=ctx.meta,
        course_id=importer.course_id,
        extra={"importCounts": counts, "manifestSha256": row.manifest_sha256},
    )
    await ctx.db.commit()
    return row

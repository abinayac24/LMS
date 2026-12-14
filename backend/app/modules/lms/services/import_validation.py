"""Package validation and safe extraction (Phase 2 step 2): ``uploaded -> validating -> ready``.

``run_validation`` is request-independent: a worker builds a ``JobAuthorization`` for the package
owner (``workers/imports.py``) and calls it. It

1. claims the package (row lock + ``validating`` committed, so a duplicate job or a second worker
   sees the claim; a claim whose heartbeat is older than ``STALE_AFTER`` may be taken over);
2. inspects the ZIP central directory (no file data read) and validates the manifest and its
   cross-references (``import_format``), collecting structured issues;
3. extracts the permitted files into the tenant's staging area in chunks. Before EVERY chunk it
   calls ``job.revalidate()`` (tenant, membership, account state, permissions are re-read) and
   commits a heartbeat afterwards;
4. marks the package ``ready`` (report + manifest digest) and writes one audit row, or marks it
   ``failed`` with a stable code, removes everything it staged and writes one failure audit row.

Never created here: courses, modules, sections, lessons, ``content_files`` or any course data.

Staging layout (existing helper ``import_packages.staging_key``)::

    tenants/<tenant>/lms/imports/<import_id>/staging/files/<archive path>

Every destination key is built with ``tenant_key`` (validated segments) from a path that already
passed ``normalize_entry_path``; an existing object is never overwritten (retries first remove this
import's own staged keys, which are fully determined by the immutable package).
"""

import hashlib
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select

from app.core.errors import AppError, ForbiddenError, TenantError
from app.core.logging import get_logger
from app.core.storage import ObjectStorage, StorageLimitExceeded
from app.modules.crud.toolkit import audit
from app.modules.lms.content_rules import clean_markdown
from app.modules.lms.filetypes import SNIFF_BYTES, file_type_for
from app.modules.lms.import_format import (
    BODY_FILE_EXTENSION,
    MANIFEST_NAME,
    MAX_BODY_FILE_BYTES,
    all_lessons,
    check_manifest,
    declared_file_paths,
    parse_manifest,
)
from app.modules.lms.markdown_images import base_dir_of, check_body_images
from app.modules.lms.models import ContentImport
from app.modules.lms.services import import_packages as packages
from app.modules.lms.services.job_context import JobAuthorization
from app.modules.lms.services.zip_reader import (
    MAX_ISSUES,
    EntryRejected,
    ExtractionBudget,
    Issue,
    ZipEntry,
    ZipInspection,
    ZipLimits,
    ZipRejected,
    inspect_archive,
    read_entry_bytes,
    read_range,
    stream_entry,
)

logger = get_logger(__name__)

STALE_AFTER = timedelta(minutes=30)  # a 'validating' claim without a heartbeat for this long
CHUNK_FILES = 25
CHUNK_BYTES = 64 * 1024 * 1024
MAX_MESSAGE_CHARS = 1500

# Failure codes a user may retry without re-uploading (nothing wrong with the package itself).
TRANSIENT_CODES = frozenset({"INTERNAL_ERROR", "AUTHORIZATION_LOST", "STORAGE_ERROR"})


class ValidationFailure(Exception):
    """The package (not the system) is at fault; ``issues`` explain why."""

    def __init__(
        self,
        code: str,
        message: str,
        issues: list[Issue] | None = None,
        *,
        truncated: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.issues = issues or []
        self.truncated = truncated


def staged_key(tenant_id: uuid.UUID, import_id: uuid.UUID, path: str) -> str:
    return packages.staging_key(tenant_id, import_id, "files", *path.split("/"))


@dataclass
class Staging:
    """Keys this run wrote (or may have written in an earlier attempt), for cleanup."""

    storage: ObjectStorage
    written: list[str] = field(default_factory=list)

    async def remove(self, keys: list[str]) -> None:
        for key in keys:
            try:
                await self.storage.delete(key)
            except Exception:  # noqa: BLE001 - cleanup must not mask the real failure
                logger.warning("import_staging_cleanup_failed")

    async def cleanup(self) -> None:
        await self.remove(self.written)
        self.written.clear()


def _is_stale(row: ContentImport) -> bool:
    updated = row.updated_at
    return updated is not None and datetime.now(UTC) - updated > STALE_AFTER


def can_start(row: ContentImport) -> bool:
    """Whether a validation job may (re)start for this row."""
    return row.status == "uploaded" or (row.status == "validating" and _is_stale(row))


def _report_errors(issues: list[Issue], truncated: bool = False) -> dict[str, Any]:
    return {
        "errors": [i.as_dict() for i in issues[:MAX_ISSUES]],
        "errorsTruncated": truncated or len(issues) > MAX_ISSUES,
    }


def _message(issues: list[Issue], fallback: str) -> str:
    if not issues:
        return fallback
    lines = [f"{i.path + ': ' if i.path else ''}{i.message}" for i in issues[:10]]
    return "\n".join(lines)[:MAX_MESSAGE_CHARS]


# ----------------------------------------------------------------------------- claim / finish
async def _claim(job: JobAuthorization, import_id: uuid.UUID) -> ContentImport | None:
    """Move ``uploaded`` (or a stale ``validating``) to ``validating`` and COMMIT the claim.

    Returns None when there is nothing to do: unknown/deleted package, another worker is
    processing it, or it already finished (idempotent duplicate job)."""
    ctx = job.ctx
    try:
        row = await packages.load_package(ctx, import_id, lock=True)
    except AppError:
        return None
    if not can_start(row):
        await ctx.db.rollback()
        return None
    row.status = "validating"
    row.error_code = None
    row.error_message = None
    row.report = None
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.commit()
    return row


async def _heartbeat(job: JobAuthorization, import_id: uuid.UUID) -> None:
    row = await packages.load_package(job.ctx, import_id, lock=True)
    if row.status != "validating":
        raise ValidationFailure("IMPORT_STATE_CHANGED", "The package was changed while validating.")
    row.version += 1  # bumps updated_at through the trigger: the claim stays fresh
    row.updated_by = job.ctx.user_id
    await job.ctx.db.commit()


async def _finish_ready(
    job: JobAuthorization,
    import_id: uuid.UUID,
    summary: dict[str, Any],
    manifest_sha: str,
    entries: int,
    total_bytes: int,
) -> ContentImport:
    ctx = job.ctx
    row = await packages.load_package(ctx, import_id, lock=True)
    row.status = "ready"
    row.report = {
        **summary,
        "entries": entries,
        "uncompressedBytes": total_bytes,
        "errors": [],
        "errorsTruncated": False,
    }
    row.manifest_sha256 = manifest_sha
    row.error_code = None
    row.error_message = None
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.import_package.validated",
        "content_import",
        row.id,
        {
            "counts": summary.get("counts"),
            "entries": entries,
            "uncompressedBytes": total_bytes,
            "manifestSha256": manifest_sha,
        },
    )
    await ctx.db.commit()
    return row


async def fail_package(
    job: JobAuthorization | None,
    db: Any,
    user_id: uuid.UUID,
    import_id: uuid.UUID,
    code: str,
    message: str,
    report: dict[str, Any] | None = None,
) -> None:
    """Persist the failed state (own transaction work; roll back whatever was pending first)."""
    try:
        await db.rollback()
        row = (
            await db.execute(
                select(ContentImport)
                .where(
                    ContentImport.id == import_id,
                    ContentImport.created_by == user_id,
                    ContentImport.status.in_(("uploaded", "validating")),
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if row is None:
            return
        row.status = "failed"
        row.error_code = code
        row.error_message = message[:MAX_MESSAGE_CHARS]
        row.report = report
        row.updated_by = user_id
        row.version += 1
        await db.flush()
        if job is not None:
            await audit(
                job.ctx,
                "lms.import_package.validation_failed",
                "content_import",
                import_id,
                {"code": code},
                reason=code,
                outcome="failed",
            )
        await db.commit()
    except Exception:  # noqa: BLE001 - the original failure is what matters
        logger.exception("import_fail_state_not_saved", import_id=str(import_id))
        await db.rollback()


# ----------------------------------------------------------------------------- the pipeline
async def run_validation(
    job: JobAuthorization,
    storage: ObjectStorage,
    import_id: uuid.UUID,
    limits: ZipLimits,
    *,
    chunk_files: int = CHUNK_FILES,
    chunk_bytes: int = CHUNK_BYTES,
) -> ContentImport | None:
    """Validate and extract one package for the job's user. See the module docstring."""
    ctx = job.ctx
    row = await _claim(job, import_id)
    if row is None:
        return None
    key = row.storage_key
    tenant_id, user_id = ctx.tenant_id, ctx.user_id
    staging = Staging(storage)
    try:
        await job.revalidate()
        if not await packages.package_available(storage, row):
            raise ValidationFailure(
                "PACKAGE_MISSING", "The uploaded package is no longer available."
            )
        archive_size = int(row.size_bytes or 0)

        inspection = await inspect_archive(storage, key, archive_size, limits)
        files = {e.path.casefold(): e for e in inspection.files}
        manifest_entry = files.get(MANIFEST_NAME)
        issues = list(inspection.issues)
        if manifest_entry is None or manifest_entry.path != MANIFEST_NAME:
            issues.append(
                Issue("MANIFEST_MISSING", f"The package must contain {MANIFEST_NAME} at its root.")
            )
        if issues:
            raise ValidationFailure(
                "PACKAGE_INVALID",
                "The package is not valid.",
                issues,
                truncated=inspection.truncated,
            )
        assert manifest_entry is not None

        raw_manifest = await read_entry_bytes(
            storage, key, inspection, manifest_entry, limits, max_bytes=limits.max_manifest_bytes
        )
        manifest, manifest_issues = parse_manifest(raw_manifest)
        if manifest is None:
            raise ValidationFailure(
                "MANIFEST_INVALID", "The manifest is not valid.", manifest_issues
            )
        cross_issues, summary = check_manifest(manifest, files, limits)
        if cross_issues:
            raise ValidationFailure("PACKAGE_INVALID", "The package is not valid.", cross_issues)
        manifest_sha = hashlib.sha256(raw_manifest).hexdigest()
        await _heartbeat(job, import_id)

        # leftovers of an earlier attempt of THIS import (keys are fully determined by the package)
        targets = {e.path: staged_key(tenant_id, import_id, e.path) for e in inspection.files}
        await staging.remove(list(targets.values()))

        resource_paths, body_paths = _roles(manifest)
        body_images = _body_image_scopes(manifest, limits)
        budget = ExtractionBudget(max_total=limits.max_total_bytes)
        pending = list(inspection.files)
        while pending:
            chunk: list[ZipEntry] = []
            size = 0
            while pending and len(chunk) < chunk_files and (not chunk or size < chunk_bytes):
                entry = pending.pop(0)
                chunk.append(entry)
                size += entry.size
            await job.revalidate()  # before every chunk: tenant, membership, permissions
            for entry in chunk:
                await _extract(
                    storage, key, inspection, entry, targets[entry.path], limits, budget, staging
                )
                await _check_extracted(
                    storage,
                    targets[entry.path],
                    entry,
                    entry.path.casefold() in resource_paths,
                    entry.path.casefold() in body_paths,
                    body_images.get(entry.path.casefold(), []),
                    limits,
                )
            await _heartbeat(job, import_id)

        ready = await _finish_ready(
            job,
            import_id,
            summary,
            manifest_sha,
            len(inspection.files),
            inspection.total_uncompressed,
        )
        logger.info(
            "import_validation_ready",
            import_id=str(import_id),
            files=len(inspection.files),
            revalidations=job.revalidations,
        )
        return ready
    except ValidationFailure as exc:
        await staging.cleanup()
        report = _report_errors(exc.issues, exc.truncated)
        await fail_package(
            job, ctx.db, user_id, import_id, exc.code, _message(exc.issues, exc.message), report
        )
    except (ZipRejected, EntryRejected) as exc:
        await staging.cleanup()
        issue = Issue(exc.code, exc.message, getattr(exc, "path", None))
        await fail_package(
            job,
            ctx.db,
            user_id,
            import_id,
            exc.code,
            _message([issue], exc.message),
            _report_errors([issue]),
        )
    except (ForbiddenError, TenantError):
        await staging.cleanup()
        await fail_package(
            job,
            ctx.db,
            user_id,
            import_id,
            "AUTHORIZATION_LOST",
            "The importing user or institution is no longer allowed to import.",
        )
    except Exception:  # noqa: BLE001 - no internal detail is stored or shown
        logger.exception("import_validation_error", import_id=str(import_id))
        await staging.cleanup()
        await fail_package(
            job,
            ctx.db,
            user_id,
            import_id,
            "INTERNAL_ERROR",
            "Validation failed because of an internal error. Try again later.",
        )
    return None


def _roles(manifest: Any) -> tuple[set[str], set[str]]:
    """Archive paths used as resources and as lesson body files (casefolded keys not needed:
    manifest paths were already matched to entries case-insensitively)."""
    resources: set[str] = set()
    bodies: set[str] = set()
    for _, lesson in all_lessons(manifest):
        if lesson.body_file:
            bodies.add(lesson.body_file.casefold())
        for resource in lesson.resources:
            if resource.kind == "file" and resource.path:
                resources.add(resource.path.casefold())
    return resources, bodies


def _body_image_scopes(manifest: Any, limits: ZipLimits) -> dict[str, list[set[str]]]:
    """Per lesson body file (casefolded path): the file resources of every lesson that uses it,
    i.e. the images that body may embed."""
    scopes: dict[str, list[set[str]]] = {}
    for _, lesson in all_lessons(manifest):
        if lesson.body_file:
            scopes.setdefault(lesson.body_file.casefold(), []).append(
                declared_file_paths(lesson, limits)
            )
    return scopes


async def _extract(
    storage: ObjectStorage,
    package_key: str,
    inspection: ZipInspection,
    entry: ZipEntry,
    dest: str,
    limits: ZipLimits,
    budget: ExtractionBudget,
    staging: Staging,
) -> None:
    """Stream one entry to ``dest``. The destination must not exist; a rejected stream leaves no
    file behind (``put_stream`` discards its temporary file) and everything staged is removed by the
    caller."""
    if await storage.exists(dest):
        raise EntryRejected("ENTRY_EXISTS", "A staging file already exists.", entry.path)
    stream: AsyncIterator[bytes] = stream_entry(
        storage, package_key, inspection, entry, limits, budget
    )
    try:
        size, _digest = await storage.put_stream(dest, stream, max_bytes=max(entry.size, 1))
    except StorageLimitExceeded:
        raise EntryRejected(
            "ENTRY_SIZE_MISMATCH", "A file is larger than its declared size.", entry.path
        ) from None
    staging.written.append(dest)  # from here on a failure must remove it
    if size != entry.size:
        raise EntryRejected(
            "ENTRY_SIZE_MISMATCH", "A file does not match its declared size.", entry.path
        )


async def _check_extracted(
    storage: ObjectStorage,
    dest: str,
    entry: ZipEntry,
    is_resource: bool,
    is_body: bool,
    image_scopes: list[set[str]] | None = None,
    limits: ZipLimits | None = None,
) -> None:
    """Content checks on what reached staging: magic bytes for resource files, UTF-8 Markdown for
    lesson body files (the same rules the upload API applies to course files and drafts)."""
    if is_resource:
        extension = entry.path.rsplit(".", 1)[-1].lower()
        file_type = file_type_for(extension)
        head = await read_range(storage, dest, 0, min(entry.size, SNIFF_BYTES))
        if entry.size == 0 or not file_type.matches(head):
            raise EntryRejected(
                "FILE_CONTENT_MISMATCH",
                "The file content does not match its extension.",
                entry.path,
            )
    if is_body:
        if (
            entry.path.rsplit(".", 1)[-1].lower() != BODY_FILE_EXTENSION
            or entry.size > MAX_BODY_FILE_BYTES
        ):
            raise EntryRejected(
                "BODY_FILE_INVALID", "The lesson body file is not valid.", entry.path
            )
        data = await read_range(storage, dest, 0, entry.size)
        try:
            text = clean_markdown(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise EntryRejected(
                "BODY_FILE_INVALID", "The lesson body file is not valid UTF-8 Markdown.", entry.path
            ) from exc
        for declared in image_scopes or []:
            problems = check_body_images(
                text, base_dir_of(entry.path), declared, limits or ZipLimits(), entry.path
            )
            if problems:
                raise EntryRejected(problems[0].code, problems[0].message, entry.path)


async def purge_staging(
    storage: ObjectStorage,
    tenant_id: uuid.UUID,
    import_id: uuid.UUID,
    row: ContentImport,
    limits: ZipLimits,
) -> int:
    """Delete every staged file of an import (used when a ready package is deleted). The keys are
    recomputed from the stored package; a package that cannot be read leaves nothing to find."""
    if not await packages.package_available(storage, row):
        return 0
    try:
        inspection = await inspect_archive(
            storage, row.storage_key, int(row.size_bytes or 0), limits
        )
    except ZipRejected:
        return 0
    staging = Staging(storage, [staged_key(tenant_id, import_id, e.path) for e in inspection.files])
    count = len(staging.written)
    await staging.cleanup()
    return count

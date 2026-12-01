"""Import-package storage lifecycle (request-free, usable from API handlers and workers).

Layout (all under the tenant prefix, so ``tenant_key`` validates every segment)::

    tenants/<tenant>/lms/imports/<import_id>/package.zip   the uploaded ZIP (this module)
    tenants/<tenant>/lms/imports/<import_id>/staging/...   extraction area (a LATER step; only the
                                                           key helper exists here)

Lifecycle of ``content_imports.status``::

    uploading -> uploaded -> validating -> ready -> importing -> completed
    any state before completion -> failed;  any non-running state -> deleted (soft delete)

This step implements ``uploading -> uploaded | failed`` and ``-> deleted``. The other states are
reserved for the extraction / parsing / import steps (the table CHECK already allows them).

Rules (same as the other LMS services): functions flush but never commit; the caller owns the
transaction. A package is owned by the user who uploaded it: every read here filters on
``created_by == ctx.user_id`` (a worker builds a job context for that same user), and RLS limits
everything to the tenant. Nothing inside a package is trusted for tenant, user or permission data.
"""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.authz.context import AuthContext
from app.core.errors import BusinessRuleError, ConflictError, NotFoundError
from app.core.storage import ObjectStorage, StorageLimitExceeded, tenant_key
from app.modules.crud.toolkit import audit
from app.modules.lms.filetypes import clean_filename
from app.modules.lms.models import ContentImport

STALE_AFTER = timedelta(hours=24)
RUNNING = ("validating", "importing")
ZIP_MAGIC = b"PK\x03\x04"  # a non-empty ZIP; an empty archive (PK\x05\x06) is useless as a package


def package_key(tenant_id: uuid.UUID, import_id: uuid.UUID) -> str:
    return tenant_key(tenant_id, "lms", "imports", str(import_id), "package.zip")


def staging_key(tenant_id: uuid.UUID, import_id: uuid.UUID, *parts: str) -> str:
    """Key under the future extraction area of one import (segments are validated)."""
    return tenant_key(tenant_id, "lms", "imports", str(import_id), "staging", *parts)


async def load_package(
    ctx: AuthContext, import_id: uuid.UUID, *, lock: bool = False
) -> ContentImport:
    """The caller's own, not-deleted package; anything else is simply not found."""
    stmt = select(ContentImport).where(
        ContentImport.id == import_id,
        ContentImport.created_by == ctx.user_id,
        ContentImport.status != "deleted",
    )
    if lock:
        stmt = stmt.with_for_update()
    row = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Import package not found")
    return row


async def list_packages(ctx: AuthContext, limit: int = 50) -> list[ContentImport]:
    rows = await ctx.db.execute(
        select(ContentImport)
        .where(ContentImport.created_by == ctx.user_id, ContentImport.status != "deleted")
        .order_by(ContentImport.created_at.desc())
        .limit(limit)
    )
    return list(rows.scalars().all())


async def purge_stale(ctx: AuthContext, storage: ObjectStorage) -> int:
    """Uploads that never finished (client gone, crash) older than 24 h: mark failed, drop bytes."""
    cutoff = datetime.now(UTC) - STALE_AFTER
    rows = (
        (
            await ctx.db.execute(
                select(ContentImport)
                .where(ContentImport.status == "uploading", ContentImport.created_at < cutoff)
                .with_for_update(skip_locked=True)
            )
        )
        .scalars()
        .all()
    )
    for row in rows:
        row.status = "failed"
        row.error_code = "UPLOAD_ABANDONED"
        row.error_message = "The upload was not completed."
        await storage.delete(row.storage_key)
    await ctx.db.flush()
    return len(rows)


async def begin_package(ctx: AuthContext, storage: ObjectStorage, filename: str) -> ContentImport:
    """Register a package (status ``uploading``). Validates the file name only; the bytes follow
    through ``store_package``. The caller commits so the row exists while the bytes stream."""
    try:
        name, extension = clean_filename(filename)
    except ValueError as exc:
        raise BusinessRuleError(str(exc), code="INVALID_FILENAME") from exc
    if extension != "zip":
        raise BusinessRuleError(
            "Import packages must be .zip files", code="PACKAGE_TYPE_NOT_ALLOWED"
        )
    await purge_stale(ctx, storage)
    import_id = uuid.uuid4()
    row = ContentImport(
        id=import_id,
        tenant_id=ctx.tenant_id,
        kind="course_package",
        status="uploading",
        storage_backend="local",  # informational; the adapter always comes from settings
        storage_key=package_key(ctx.tenant_id, import_id),
        original_filename=name,
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(row)
    await ctx.db.flush()
    return row


def _fail(row: ContentImport, user: uuid.UUID, code: str, message: str) -> BusinessRuleError:
    row.status = "failed"
    row.error_code = code
    row.error_message = message
    row.updated_by = user
    return BusinessRuleError(message, code=code)


async def store_package(
    ctx: AuthContext,
    storage: ObjectStorage,
    import_id: uuid.UUID,
    chunks: AsyncIterator[bytes],
    *,
    max_bytes: int,
) -> ContentImport:
    """Stream the bytes into the package key, verify and mark ``uploaded``.

    On a rejected package (too large, empty, not a ZIP) the object is removed, the row becomes
    ``failed`` (flushed) and a ``BusinessRuleError`` is raised: the caller must COMMIT before
    re-raising so the failed state is kept. Never commits itself.
    """
    row = await load_package(ctx, import_id, lock=True)
    if row.status != "uploading":
        raise ConflictError("This package was already uploaded.", code="UPLOAD_COMPLETE")
    key = row.storage_key
    try:
        size, digest = await storage.put_stream(key, chunks, max_bytes=max_bytes)
    except StorageLimitExceeded:
        await storage.delete(key)
        error = _fail(
            row, ctx.user_id, "PACKAGE_TOO_LARGE", "The package is larger than the allowed size."
        )
        await ctx.db.flush()
        raise error from None
    if size == 0:
        await storage.delete(key)
        error = _fail(row, ctx.user_id, "PACKAGE_EMPTY", "The package is empty.")
        await ctx.db.flush()
        raise error
    head = b""
    async for block in storage.iter_range(key, 0, 3):
        head += block
    if head[:4] != ZIP_MAGIC:
        await storage.delete(key)
        error = _fail(row, ctx.user_id, "PACKAGE_NOT_ZIP", "The file is not a ZIP archive.")
        await ctx.db.flush()
        raise error
    row.status = "uploaded"
    row.size_bytes = size
    row.sha256 = digest
    row.uploaded_at = datetime.now(UTC)
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.import_package.uploaded",
        "content_import",
        row.id,
        {"filename": row.original_filename, "sizeBytes": size, "sha256": digest},
    )
    return row


async def delete_package(ctx: AuthContext, storage: ObjectStorage, import_id: uuid.UUID) -> None:
    row = await load_package(ctx, import_id, lock=True)
    if row.status in RUNNING:
        raise ConflictError("This package is being processed.", code="IMPORT_IN_PROGRESS")
    previous = row.status
    row.status = "deleted"
    row.deleted_at = datetime.now(UTC)
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.flush()
    await storage.delete(row.storage_key)
    await audit(
        ctx,
        "lms.import_package.deleted",
        "content_import",
        row.id,
        {"filename": row.original_filename, "previousStatus": previous},
    )


async def package_available(storage: ObjectStorage, row: ContentImport) -> bool:
    """For workers: the object exists and has the size recorded at upload time (the digest is
    re-checked by whoever reads the whole stream)."""
    if row.size_bytes is None or not await storage.exists(row.storage_key):
        return False
    return int(await storage.size(row.storage_key)) == int(row.size_bytes)


def iter_package(storage: ObjectStorage, row: ContentImport) -> AsyncIterator[bytes]:
    """Stream the stored package (workers: feed it to a ZIP reader in a later step)."""
    if row.size_bytes is None or row.size_bytes <= 0:
        raise BusinessRuleError("The package has not been uploaded.", code="PACKAGE_NOT_UPLOADED")
    return storage.iter_range(row.storage_key, 0, int(row.size_bytes) - 1)

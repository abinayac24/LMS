"""Moodle backup (.mbz) submissions: upload -> quarantine -> archive check -> malware scan -> conversion ->
package validation -> awaiting platform review.

What this module does, and deliberately does NOT do
---------------------------------------------------
* It runs the EXISTING offline converter (``datasets/tools/moodle_converter``, mounted at ``converter_tools_dir``)
  and the EXISTING package validation of the catalogue (``dataset_catalog._check_package``) and the EXISTING
  ClamAV integration (``malware_scanner``). There is no second converter, scanner or validator.
* The converter is called as a library function with server-chosen arguments; nothing from the browser is ever
  passed to a shell, and every path is server-generated.
* A converted package ends in ``awaiting_platform_review``. Governance (rights, privacy, unsupported-activity
  dispositions, platform-reviewer approval bound to the package hash) is NOT performed or simulated here: the
  trusted store and the platform reviewer decide, exactly as for every other externally sourced package.
  Importing a submission as a draft course is therefore NOT implemented in this module (see the final report).
* Owner decision D6 (lifecycle of ORIGINAL backups) is undecided. This module never deletes, expires or
  retains-by-policy an accepted original: it stays in tenant quarantine storage (``original_state =
  quarantined_pending_d6``) until D6 is decided and implemented. Only (a) a rejected upload that is not an
  archive / is empty / is too large (never accepted as a backup) and (b) the temporary extraction and
  conversion work folders are removed. Real backups are refused entirely while the gate below is closed.
"""

import asyncio
import hashlib
import importlib
import json
import os
import shutil
import sys
import tempfile
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.authz.context import AuthContext
from app.core.config import Settings
from app.core.errors import BusinessRuleError, ConflictError, NotFoundError
from app.core.logging import get_logger
from app.core.storage import ObjectStorage, StorageLimitExceeded, tenant_key
from app.modules.crud.toolkit import audit
from app.modules.lms.filetypes import clean_filename
from app.modules.lms.moodle_models import FAILED_STATUSES, MoodleSubmission
from app.modules.lms.services import malware_scanner
from app.modules.lms.services.zip_reader import ZipLimits

logger = get_logger(__name__)

MAX_ATTEMPTS = 5
MAX_UNSUPPORTED_SHOWN = 200
RIGHTS_FIELDS = (
    "rightsHolder",
    "licence",
    "licenceUrl",
    "attribution",
    "grantReference",
    "grantScope",
)
GRANT_SCOPES = ("all-institutions", "named-institutions", "internal-only")
NEVER_RETRY = ("SCAN_INFECTED",)  # a detection is never retried automatically
GZIP_MAGIC = b"\x1f\x8b"
ZIP_MAGIC = b"PK\x03\x04"


# ---------------------------------------------------------------------------------------------------------------
# D6 policy gate


@dataclass(frozen=True)
class UploadPolicy:
    mode: str
    accepting: bool
    code: str | None
    message: str
    real_backups_accepted: bool


def upload_policy(settings: Settings) -> UploadPolicy:
    """Whether uploads are accepted at all. Decided only by configuration, never by the request."""
    mode = settings.moodle_upload_mode
    if mode == "synthetic_test":
        if settings.env not in ("development", "test"):
            return UploadPolicy(
                mode,
                False,
                "SYNTHETIC_MODE_NOT_ALLOWED",
                "Synthetic test mode is only available in development and test environments.",
                False,
            )
        return UploadPolicy(
            mode,
            True,
            None,
            "Synthetic test mode: only synthetic test fixtures may be uploaded. Real Moodle backups are NOT accepted "
            "until the owner approves decision D6 (original-backup retention).",
            False,
        )
    if mode == "enabled":
        if not settings.moodle_d6_approval_reference.strip():
            return UploadPolicy(
                mode,
                False,
                "D6_APPROVAL_REFERENCE_MISSING",
                "Uploads are switched on but no reference to the owner's written D6 approval is configured, so real "
                "backups are still refused.",
                False,
            )
        return UploadPolicy(
            mode, True, None, "Uploads are accepted under the approved D6 policy.", True
        )
    return UploadPolicy(
        "disabled",
        False,
        "D6_POLICY_UNRESOLVED",
        "Moodle backup upload is not available. The owner has not yet approved how original backups are retained, "
        "who may read them and when they are deleted (decision D6), so no real backup is accepted. Ask your platform "
        "administrator.",
        False,
    )


def require_accepting(settings: Settings) -> None:
    policy = upload_policy(settings)
    if not policy.accepting:
        raise ConflictError(policy.message, code=policy.code or "UPLOAD_NOT_AVAILABLE")


# ---------------------------------------------------------------------------------------------------------------
# keys and rights claim


def original_key(tenant_id: uuid.UUID, submission_id: uuid.UUID) -> str:
    return tenant_key(tenant_id, "moodle", "quarantine", str(submission_id), "original.mbz")


def package_key(tenant_id: uuid.UUID, submission_id: uuid.UUID) -> str:
    return tenant_key(tenant_id, "moodle", "submissions", str(submission_id), "package.zip")


def clean_rights_claim(raw: dict[str, str | None]) -> dict[str, str] | None:
    """What the uploader typed about rights. A CLAIM only: never verified here, never an approval."""
    out: dict[str, str] = {}
    for key in RIGHTS_FIELDS:
        value = raw.get(key)
        if value is None or not value.strip():
            continue
        value = value.strip()
        if len(value) > 500:
            raise BusinessRuleError(
                f"{key} must be at most 500 characters", code="INVALID_RIGHTS_CLAIM"
            )
        out[key] = value
    if out.get("licenceUrl") and not out["licenceUrl"].startswith("https://"):
        raise BusinessRuleError("licenceUrl must start with https://", code="INVALID_RIGHTS_CLAIM")
    if out.get("grantScope") and out["grantScope"] not in GRANT_SCOPES:
        raise BusinessRuleError(
            f"grantScope must be one of {list(GRANT_SCOPES)}", code="INVALID_RIGHTS_CLAIM"
        )
    return out or None


# ---------------------------------------------------------------------------------------------------------------
# API side


async def load(
    ctx: AuthContext, submission_id: uuid.UUID, *, lock: bool = False
) -> MoodleSubmission:
    stmt = select(MoodleSubmission).where(
        MoodleSubmission.id == submission_id, MoodleSubmission.created_by == ctx.user_id
    )
    if lock:
        stmt = stmt.with_for_update()
    row = (await ctx.db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise NotFoundError(
            "Moodle submission not found"
        )  # also for another user's or another institution's row
    return row


async def list_mine(ctx: AuthContext, limit: int = 50) -> list[MoodleSubmission]:
    rows = await ctx.db.execute(
        select(MoodleSubmission)
        .where(MoodleSubmission.created_by == ctx.user_id)
        .order_by(MoodleSubmission.created_at.desc())
        .limit(limit)
    )
    return list(rows.scalars().all())


async def begin(
    ctx: AuthContext, settings: Settings, filename: str, rights: dict[str, str | None]
) -> MoodleSubmission:
    """Register a submission (status ``uploading``) after the policy gate and the file-name check. The bytes follow
    through ``store``. The caller commits so the row exists while the bytes stream."""
    require_accepting(settings)
    try:
        name, extension = clean_filename(filename)
    except ValueError as exc:
        raise BusinessRuleError(str(exc), code="INVALID_FILENAME") from exc
    if extension != "mbz":
        raise BusinessRuleError(
            "Moodle backups must be .mbz files", code="SUBMISSION_TYPE_NOT_ALLOWED"
        )
    claim = clean_rights_claim(rights)
    submission_id = uuid.uuid4()
    row = MoodleSubmission(
        id=submission_id,
        tenant_id=ctx.tenant_id,
        status="uploading",
        original_filename=name,
        original_storage_key=original_key(ctx.tenant_id, submission_id),
        dataset_key=f"moodle-{submission_id.hex[:12]}",
        rights_claim=claim,
        created_by=ctx.user_id,
        updated_by=ctx.user_id,
    )
    ctx.db.add(row)
    await ctx.db.flush()
    return row


def _reject(row: MoodleSubmission, user: uuid.UUID, code: str, message: str) -> BusinessRuleError:
    row.status = "failed"
    row.error_code = code
    row.error_message = message
    row.updated_by = user
    return BusinessRuleError(message, code=code)


async def store(
    ctx: AuthContext,
    storage: ObjectStorage,
    submission_id: uuid.UUID,
    chunks: AsyncIterator[bytes],
    *,
    max_bytes: int,
) -> MoodleSubmission:
    """Stream the bytes into tenant quarantine storage, check the size and the archive signature, detect a
    duplicate, and mark ``uploaded``. A rejected upload is removed (it was never accepted as a backup) and the row
    becomes ``failed``; the caller must COMMIT before re-raising. Never commits itself."""
    row = await load(ctx, submission_id, lock=True)
    if row.status != "uploading":
        raise ConflictError("This submission was already uploaded.", code="UPLOAD_COMPLETE")
    key = row.original_storage_key
    try:
        size, digest = await storage.put_stream(key, chunks, max_bytes=max_bytes)
    except StorageLimitExceeded:
        await storage.delete(key)
        error = _reject(
            row, ctx.user_id, "SUBMISSION_TOO_LARGE", "The backup is larger than the allowed size."
        )
        await ctx.db.flush()
        raise error from None
    if size == 0:
        await storage.delete(key)
        error = _reject(row, ctx.user_id, "SUBMISSION_EMPTY", "The file is empty.")
        await ctx.db.flush()
        raise error
    head = b""
    async for block in storage.iter_range(key, 0, 3):
        head += block
    if not (head[:2] == GZIP_MAGIC or head[:4] == ZIP_MAGIC):
        await storage.delete(key)
        error = _reject(
            row,
            ctx.user_id,
            "SUBMISSION_NOT_ARCHIVE",
            "The file is not a Moodle backup archive (gzip or zip).",
        )
        await ctx.db.flush()
        raise error
    duplicate = await ctx.db.scalar(
        select(MoodleSubmission.id).where(
            MoodleSubmission.sha256 == digest,
            MoodleSubmission.id != row.id,
            MoodleSubmission.status.notin_(FAILED_STATUSES),
        )
    )
    if duplicate is not None:
        await storage.delete(key)  # byte-identical to a submission that is already in the pipeline
        error = _reject(
            row,
            ctx.user_id,
            "DUPLICATE_SUBMISSION",
            "This exact backup was already submitted by your institution.",
        )
        await ctx.db.flush()
        raise error
    row.status = "uploaded"
    row.size_bytes = size
    row.sha256 = digest
    row.updated_by = ctx.user_id
    row.version += 1
    try:
        await ctx.db.flush()
    except IntegrityError:  # a concurrent identical upload won the partial unique index
        raise ConflictError(
            "This exact backup was already submitted by your institution.",
            code="DUPLICATE_SUBMISSION",
        ) from None
    await audit(
        ctx,
        "lms.moodle_submission.uploaded",
        "moodle_submission",
        row.id,
        {
            "filename": row.original_filename,
            "sizeBytes": size,
            "sha256": digest,
            "claimSupplied": bool(row.rights_claim),
        },
    )
    return row


def can_retry(row: MoodleSubmission) -> bool:
    return (
        row.status in FAILED_STATUSES
        and row.size_bytes is not None  # a rejected upload kept no bytes: submit a new file instead
        and row.sha256 is not None
        and row.error_code not in NEVER_RETRY
        and row.attempt < MAX_ATTEMPTS
    )


async def reset_for_retry(ctx: AuthContext, row: MoodleSubmission) -> None:
    if row.status in FAILED_STATUSES and row.attempt >= MAX_ATTEMPTS:
        raise ConflictError("The retry limit was reached.", code="RETRY_LIMIT")
    if not can_retry(row) or row.size_bytes is None or row.sha256 is None:
        raise ConflictError("This submission cannot be retried.", code="SUBMISSION_STATE")
    row.status = "uploaded"
    row.error_code = None
    row.error_message = None
    row.scan = None
    row.conversion = None
    row.validation = None
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.moodle_submission.retried",
        "moodle_submission",
        row.id,
        {"attempt": row.attempt + 1},
    )


# ---------------------------------------------------------------------------------------------------------------
# worker side (request-free; the caller owns a tenant-bound session)


class StepFailed(Exception):
    def __init__(self, status: str, code: str, message: str, **evidence: Any) -> None:
        super().__init__(message)
        self.status, self.code, self.message, self.evidence = status, code, message, evidence


def _load_converter(settings: Settings) -> tuple[Any, Any, Any]:
    tools = Path(settings.converter_tools_dir)
    if not (tools / "moodle_converter").is_dir():
        raise StepFailed(
            "failed",
            "CONVERTER_UNAVAILABLE",
            "The Moodle converter is not installed on this server.",
        )
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    archive = importlib.import_module("moodle_converter.archive")
    limits = importlib.import_module("moodle_converter.limits")
    errors = importlib.import_module("moodle_converter.errors")
    return archive, limits, errors


async def _materialize(storage: ObjectStorage, key: str, size: int, dest: Path) -> None:
    def _open() -> Any:
        return dest.open("wb")

    handle = await asyncio.to_thread(_open)
    try:
        async for block in storage.iter_range(key, 0, size - 1):
            await asyncio.to_thread(handle.write, block)
    finally:
        await asyncio.to_thread(handle.close)


CONVERTER_TIMEOUT_SECONDS = 900


async def _run_converter(
    settings: Settings, backup: Path, out_dir: Path, key: str, provenance: Path | None, work: Path
) -> tuple[int, dict[str, Any]]:
    """Run the existing converter CLI as a CHILD PROCESS with a fixed argument list (no shell; every value is
    server-generated, nothing from the browser is an argument). A subprocess is required because the converter
    replaces `socket.socket` for its whole process while it runs (its offline tripwire): doing that inside the
    worker would break the database and Redis connections of every other job. It also gives a hard timeout."""
    script = Path(settings.converter_tools_dir) / "moodle_convert.py"
    if not script.is_file():
        raise StepFailed(
            "failed",
            "CONVERTER_UNAVAILABLE",
            "The Moodle converter is not installed on this server.",
        )
    argv = [
        sys.executable,
        str(script),
        str(backup),
        "--out",
        str(out_dir),
        "--key",
        key,
        "--version",
        "1.0",
        "--content-version",
        "1",
        "--email-policy",
        "redact",
    ]
    if provenance is not None:
        argv += ["--provenance", str(provenance)]
    proc = await asyncio.create_subprocess_exec(
        *argv,
        cwd=str(work),
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
        env={
            "PATH": os.environ.get("PATH", ""),
            "PYTHONIOENCODING": "utf-8",
            "PYTHONDONTWRITEBYTECODE": "1",
        },
    )
    try:
        _, stderr = await asyncio.wait_for(proc.communicate(), timeout=CONVERTER_TIMEOUT_SECONDS)
    except TimeoutError:
        proc.kill()
        await proc.wait()
        raise StepFailed(
            "conversion_failed",
            "CONVERSION_TIMEOUT",
            "The conversion took too long and was stopped.",
        ) from None
    report: dict[str, Any] = {}
    report_path = out_dir / "conversion-report.json"
    if report_path.is_file():
        try:
            loaded = json.loads(report_path.read_text(encoding="utf-8"))
            report = loaded if isinstance(loaded, dict) else {}
        except (OSError, ValueError):
            report = {}
    code = proc.returncode if proc.returncode is not None else 4
    if code == 1:  # usage error (for example an invalid rights claim): nothing was converted
        raise StepFailed(
            "conversion_failed",
            "CONVERSION_USAGE",
            (stderr.decode("utf-8", "replace").strip() or "Invalid conversion options.")[:500],
        )
    return code, report


def _summarise_report(report: dict[str, Any]) -> dict[str, Any]:
    """The review-relevant part of the converter's report. No file content, no personal data (the converter's own
    privacy rules already ran); unsupported items are listed so a reviewer can give each a disposition."""
    completeness = report.get("completeness") or {}
    unsupported = report.get("unsupported") or []
    return {
        "status": report.get("status"),
        "completeness": {
            k: completeness.get(k)
            for k in ("complete", "converted", "partial", "unsupported", "statement")
        },
        "unsupportedCount": len(unsupported),
        "unsupported": unsupported[:MAX_UNSUPPORTED_SHOWN],
        "unsupportedTruncated": len(unsupported) > MAX_UNSUPPORTED_SHOWN,
        "converterVersion": (report.get("tool") or {}).get("version")
        if isinstance(report.get("tool"), dict)
        else None,
    }


async def run_pipeline(
    session: Any, settings: Settings, storage: ObjectStorage, row: MoodleSubmission
) -> None:
    """scan -> convert -> validate, recording the evidence of each step on ``row`` (committing between steps). Never
    imports anything and never approves anything. Raises nothing: every failure becomes a failed status."""
    work = Path(await asyncio.to_thread(tempfile.mkdtemp, prefix="mbz-work-"))
    try:
        try:
            await _pipeline(session, settings, storage, row, work)
        except StepFailed as failure:
            row.status = failure.status
            row.error_code = failure.code
            row.error_message = failure.message[:500]
            if failure.evidence.get("scan") is not None:
                row.scan = failure.evidence["scan"]
            if failure.evidence.get("conversion") is not None:
                row.conversion = failure.evidence["conversion"]
            if failure.evidence.get("validation") is not None:
                row.validation = failure.evidence["validation"]
            await session.commit()
        except Exception as exc:  # unexpected: fail closed, never leave the row in a running state
            logger.exception(
                "moodle_submission_failed", submission_id=str(row.id), error=type(exc).__name__
            )
            await session.rollback()
            row = await session.get(MoodleSubmission, row.id, populate_existing=True) or row
            row.status = "failed"
            row.error_code = "PIPELINE_ERROR"
            row.error_message = "An unexpected error stopped the processing."
            await session.commit()
    finally:
        await asyncio.to_thread(
            shutil.rmtree, work, True
        )  # temporary extraction/conversion folders only


async def _pipeline(
    session: Any, settings: Settings, storage: ObjectStorage, row: MoodleSubmission, work: Path
) -> None:
    archive_mod, limits_mod, errors_mod = _load_converter(settings)
    assert row.size_bytes is not None
    original = work / "original.mbz"
    await _materialize(storage, row.original_storage_key, row.size_bytes, original)

    # 1. archive validation: the converter's own hardened extractor (no links, path traversal, bombs, size limits)
    row.status = "scanning"
    await session.commit()
    extract_dir = work / "extracted"
    extract_dir.mkdir()
    try:
        extracted = await asyncio.to_thread(
            archive_mod.extract, original, extract_dir, limits_mod.Limits()
        )
    except errors_mod.ConversionRefused as exc:
        raise StepFailed(
            "validation_failed", "ARCHIVE_REJECTED", f"The backup archive was refused: {exc}"[:500]
        ) from None
    except Exception as exc:  # noqa: BLE001 - any extraction problem is a rejection, never a crash
        raise StepFailed(
            "validation_failed",
            "ARCHIVE_UNREADABLE",
            f"The backup archive could not be read ({type(exc).__name__}).",
        ) from None

    # 2. malware scan of EVERY extracted file, before anything is converted (fail closed)
    expected = len(extracted.files)
    if extracted.oversized:
        scan = malware_scanner.ScanResult(
            malware_scanner.INCONCLUSIVE,
            evidence={"reason": "some archive entries are too large to scan"},
        )
    else:
        scan = await malware_scanner.scan_directory(extracted.root, expected, settings)
    scan_record = {
        "status": scan.status,
        "scanner": scan.scanner_name,
        "scannerVersion": scan.scanner_version,
        "filesScanned": scan.files_scanned,
        "infectedCount": scan.infected_count,
        "evidence": scan.evidence,
    }
    if not scan.clean:
        raise StepFailed(
            "scan_failed",
            f"SCAN_{scan.status.upper()}",
            "The malware scan did not pass."
            if scan.status == "infected"
            else "The malware scan could not be completed.",
            scan=scan_record,
        )
    row.scan = scan_record

    # 3. conversion with the existing converter (library call, server-chosen arguments, no network)
    row.status = "converting"
    await session.commit()
    out_dir = work / "converted"
    provenance: Path | None = None
    if row.rights_claim:
        provenance = work / "rights.json"
        provenance.write_text(json.dumps(row.rights_claim), encoding="utf-8")
    exit_code, report = await _run_converter(
        settings, original, out_dir, str(row.dataset_key), provenance, work
    )
    summary = _summarise_report(report)
    summary["exitCode"] = exit_code
    if exit_code != 0:
        code = {2: "CONVERSION_REFUSED", 3: "CONVERSION_INVALID"}.get(exit_code, "CONVERSION_ERROR")
        raise StepFailed(
            "conversion_failed" if exit_code in (2, 3) else "failed",
            code,
            "The backup could not be converted."
            if exit_code in (2, 3)
            else "The converter stopped unexpectedly.",
            conversion=summary,
        )
    row.conversion = summary
    zips = sorted((out_dir / "build").glob("*.zip"))
    if len(zips) != 1:
        raise StepFailed(
            "conversion_failed",
            "CONVERSION_NO_PACKAGE",
            "The converter did not produce exactly one package.",
            conversion=summary,
        )
    package = zips[0]

    # 4. validation of the generated universal package with the catalogue's own checks
    row.status = "validating"
    await session.commit()
    from app.modules.lms.services.dataset_catalog import (
        _check_package,  # the single package validator
    )

    size = package.stat().st_size
    checked = await _check_package(package, size, ZipLimits.from_settings(settings))
    issues = [{"code": i.code, "message": i.message} for i in checked.issues]
    if checked.unreadable or issues or checked.manifest is None:
        raise StepFailed(
            "validation_failed",
            "PACKAGE_INVALID",
            "The converted package did not pass validation.",
            validation={"status": "invalid", "issues": issues[:50]},
        )
    row.validation = {"status": "valid", "issues": [], "summary": checked.summary}

    # 5. keep the validated package in tenant storage; it still needs platform review before anything can import it
    digest = hashlib.sha256()
    with package.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    key = package_key(row.tenant_id, row.id)

    async def _chunks() -> AsyncIterator[bytes]:
        with package.open("rb") as h:
            while True:
                block = await asyncio.to_thread(h.read, 1024 * 1024)
                if not block:
                    return
                yield block

    stored_size, stored_sha = await storage.put_stream(key, _chunks(), max_bytes=size + 1)
    if stored_sha != digest.hexdigest():
        raise StepFailed(
            "failed",
            "PACKAGE_STORE_MISMATCH",
            "The stored package did not match what was generated.",
        )
    row.package_storage_key = key
    row.package_sha256 = stored_sha
    row.package_size_bytes = stored_size
    row.status = "awaiting_platform_review"
    row.error_code = None
    row.error_message = None
    await session.commit()


async def process(
    factory: Any, settings: Settings, tenant_id: uuid.UUID, submission_id: uuid.UUID
) -> str:
    """Claim and run one submission. Returns a short outcome for the job result.

    Identity: the payload carries only two opaque ids enqueued by server code. The tenant is bound BEFORE anything
    is read (a forged tenant id finds no row under forced RLS) and the acting user is the uploader stored on the
    row; their tenant, membership, account state and permissions are re-checked from the database here."""
    from app.authz.permissions import P
    from app.core.errors import ForbiddenError, TenantError
    from app.core.storage import get_storage
    from app.db.tenant_context import bind_tenant
    from app.modules.audit.service import RequestMeta
    from app.modules.lms.services.job_context import JobAuthorization

    async with factory() as session:
        await bind_tenant(session, tenant_id)
        owner = await session.scalar(
            select(MoodleSubmission.created_by).where(MoodleSubmission.id == submission_id)
        )
        await session.rollback()
    if owner is None:
        return "not_found"

    async with factory() as session:
        try:
            await JobAuthorization.start(
                session,
                settings,
                tenant_id=tenant_id,
                user_id=owner,
                permissions=[P.COURSE_CREATE, P.COURSE_CONTENT_MANAGE],
                redis=None,
                meta=RequestMeta(correlation_id=f"moodle:{submission_id}"),
            )
        except TenantError:
            return "tenant_inactive"  # a suspended institution: left untouched, runs after reactivation
        except ForbiddenError:
            await bind_tenant(session, tenant_id)
            lost = (
                await session.execute(
                    select(MoodleSubmission)
                    .where(MoodleSubmission.id == submission_id)
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if lost is not None and lost.status == "uploaded":
                lost.status = "failed"
                lost.error_code = "AUTHORIZATION_LOST"
                lost.error_message = (
                    "The uploading user or institution is no longer allowed to do this."
                )
                await session.commit()
            return "failed"
        await bind_tenant(session, tenant_id)
        row = (
            await session.execute(
                select(MoodleSubmission)
                .where(MoodleSubmission.id == submission_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if row is None:
            return "not_found"
        if row.status != "uploaded":
            await session.rollback()
            return "skipped"  # already running or finished: repeating the job is harmless
        row.attempt += 1
        row.status = "scanning"
        await session.commit()
        await run_pipeline(session, settings, get_storage(settings), row)
        return str(row.status)


# ---------------------------------------------------------------------------------------------------------------
# governed draft import (request side; the worker job is ``app.workers.moodle_import``)


async def _package_chunks(storage: ObjectStorage, key: str, size: int) -> AsyncIterator[bytes]:
    async for block in storage.iter_range(key, 0, size - 1):
        yield block


async def request_import(
    ctx: AuthContext, storage: ObjectStorage, settings: Settings, submission_id: uuid.UUID
) -> MoodleSubmission:
    """Queue the governed draft import of ONE approved submission of this institution.

    Refused unless the trusted platform store holds an approval bound to this exact package and review record, a
    registration of this very submission and a clean server scan (the worker checks all of it again, plus the stored
    file's hash and a fresh malware scan). Duplicate protection: the row is locked and only ``awaiting_platform_review``
    / ``import_failed`` may start; the package copy and the course are created at most once per submission. A retry
    after a failed import reuses the same package copy. Never publishes anything. Does not commit."""
    from app.modules.lms.models import ContentImport
    from app.modules.lms.services import dataset_trust as trust_store
    from app.modules.lms.services import import_packages as packages
    from app.modules.lms.services import moodle_review as review

    row = await load(ctx, submission_id, lock=True)
    if (
        row.tenant_id != ctx.tenant_id
    ):  # defence in depth; forced RLS already hides other institutions' rows
        raise NotFoundError("Moodle submission not found")
    if row.status == "imported":
        raise ConflictError("This submission was already imported.", code="ALREADY_IMPORTED")
    if row.status == "importing":
        raise ConflictError("This submission is already being imported.", code="IMPORT_IN_PROGRESS")
    if row.status not in review.IMPORTABLE:
        raise ConflictError("This submission is not ready to import.", code="SUBMISSION_STATE")
    if row.import_attempt >= review.MAX_IMPORT_ATTEMPTS:
        raise ConflictError("The import retry limit was reached.", code="RETRY_LIMIT")
    problems = review.import_problems(await trust_store.load(settings), row)
    if problems:
        raise BusinessRuleError(
            problems[0][1],
            code=problems[0][0],
            details=[{"code": c, "message": m} for c, m in problems],
        )
    assert row.package_storage_key and row.package_size_bytes and row.package_sha256
    existing = await ctx.db.get(ContentImport, row.import_id) if row.import_id else None
    if existing is None or existing.status in ("deleted", "uploading"):
        package = await packages.begin_package(ctx, storage, f"{row.dataset_key}.zip")
        stored = await packages.store_package(
            ctx,
            storage,
            package.id,
            _package_chunks(storage, row.package_storage_key, int(row.package_size_bytes)),
            max_bytes=int(settings.import_max_package_mb) * 1024 * 1024,
        )
        if stored.sha256 != row.package_sha256:
            await storage.delete(stored.storage_key)
            raise BusinessRuleError(
                "The stored package does not match the approved file.", code="PACKAGE_HASH_MISMATCH"
            )
        row.import_id = stored.id
    row.status = "importing"
    row.import_attempt += 1
    row.import_error_code = None
    row.import_error_message = None
    row.updated_by = ctx.user_id
    row.version += 1
    await ctx.db.flush()
    await audit(
        ctx,
        "lms.moodle_submission.import_requested",
        "moodle_submission",
        row.id,
        {"packageSha256": row.package_sha256, "attempt": row.import_attempt, "draftOnly": True},
    )
    return row

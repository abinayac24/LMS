"""Plan limits (Phase 4): refuse NEW items beyond what the plan allows.

Only creation is refused. Existing data is never touched, so an institution that is over a lower plan's
limit keeps what it has and simply cannot add more. Limits apply only in `enforce` mode; a limit of
`None` (or a plan without that limit) is unlimited.

Usage is counted in the caller's own tenant-bound session, so it sees rows created earlier in the same
transaction (a bulk import is checked row by row). What is counted:

* max_campuses   active campuses
* max_students   active student memberships
* max_staff      active memberships that are not students (staff, faculty, trainers, heads ...)
* max_courses    courses that are not archived
* storage_gb     bytes of files that are not deleted (declared size until the upload completes)
* max_upload_mb  the size of ONE upload (compared with the declared size)
"""

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import LicenseError
from app.entitlements import access
from app.entitlements.resolver import row_to_snapshot

GIB = 1024**3
MIB = 1024**2

LIMIT_NAMES = {
    "max_campuses": "campuses",
    "max_students": "active students",
    "max_staff": "staff, faculty and trainers",
    "max_courses": "courses",
    "storage_gb": "file storage",
    "max_upload_mb": "upload size",
}

_SNAPSHOT = text(
    "SELECT plan_code, plan_name, subscription_status, features, limits, term_end, grace_seconds,"
    " export_when_restricted, mode, license, source_version FROM tenant_entitlements WHERE tenant_id = :t"
)
_COUNTS = {
    "max_campuses": "SELECT count(*) FROM campuses WHERE status = 'active'",
    "max_students": "SELECT count(*) FROM tenant_memberships WHERE status = 'active' AND user_type = 'student'",
    "max_staff": "SELECT count(*) FROM tenant_memberships WHERE status = 'active' AND user_type <> 'student'",
    "max_courses": "SELECT count(*) FROM courses WHERE status <> 'archived'",
}
_STORAGE = "SELECT COALESCE(sum(COALESCE(size_bytes, declared_size_bytes)), 0) FROM content_files WHERE deleted_at IS NULL"


async def _limit(db: AsyncSession, tenant_id: uuid.UUID, key: str) -> int | None:
    """The plan's value for `key` when enforcing, else None (= no limit)."""
    row = (await db.execute(_SNAPSHOT, {"t": tenant_id})).first()
    if row is None:
        return None
    snapshot = row_to_snapshot(row)
    if not access.is_enforced(snapshot):
        return None
    value = snapshot.get("limits", {}).get(key)
    return None if value is None else int(value)


def _refuse(
    user_type: str, key: str, used: int | float, limit: int | float, unit: str
) -> LicenseError:
    if user_type == "student":
        return LicenseError("This is not available right now.", code="PLAN_LIMIT_REACHED")
    name = LIMIT_NAMES.get(key, key)
    return LicenseError(
        f"Your institution's plan allows {limit:g} {unit or name}; {used:g} are already used. "
        "Contact your provider to raise the limit.",
        code="PLAN_LIMIT_REACHED",
        details=[{"field": key, "message": f"limit {limit:g}, used {used:g}"}],
    )


async def ensure_capacity(
    db: AsyncSession, tenant_id: uuid.UUID, user_type: str, key: str, adding: int = 1
) -> None:
    """Refuse when creating `adding` more `key` items would pass the plan's limit."""
    limit = await _limit(db, tenant_id, key)
    if limit is None:
        return
    used = int((await db.execute(text(_COUNTS[key]))).scalar_one())
    if used + adding > limit:
        raise _refuse(user_type, key, used, limit, LIMIT_NAMES.get(key, key))


async def ensure_upload(
    db: AsyncSession, tenant_id: uuid.UUID, user_type: str, size_bytes: int
) -> None:
    """Refuse an upload that is too big for one file or that would pass the storage limit."""
    per_file = await _limit(db, tenant_id, "max_upload_mb")
    if per_file is not None and size_bytes > per_file * MIB:
        raise _refuse(user_type, "max_upload_mb", size_bytes / MIB, per_file, "MB per file")
    total = await _limit(db, tenant_id, "storage_gb")
    if total is not None:
        used = int((await db.execute(text(_STORAGE))).scalar_one())
        if used + size_bytes > total * GIB:
            raise _refuse(user_type, "storage_gb", used / GIB, total, "GB of storage")


def describe(snapshot: dict[str, Any] | None) -> dict[str, int | None]:
    """The limits of an enforcing snapshot (for later screens); empty otherwise."""
    return dict(snapshot.get("limits", {})) if access.is_enforced(snapshot) and snapshot else {}


async def usage_counts(db: AsyncSession) -> dict[str, float]:
    """What the institution uses now, per limit key (storage in GB). Staff-only: feeds "My plan"."""
    out: dict[str, float] = {}
    for key, sql in _COUNTS.items():
        out[key] = float((await db.execute(text(sql))).scalar_one())
    out["storage_gb"] = round(float((await db.execute(text(_STORAGE))).scalar_one()) / GIB, 3)
    return out

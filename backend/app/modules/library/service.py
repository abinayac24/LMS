"""Centralized Course Library: shared rules (see ``alembic/proposed/0025_course_library.py``).

Metadata only. Course content stays in the existing dataset catalogue / import pipeline: a catalogue VERSION is bound to
a catalogue package (``dataset_key`` + ``package_sha256``) and an institution's import runs through Dataset Setup into
the institution's own tables. The licence, provider and package gates below are checked when a version is published
AND again when an institution imports, so a withdrawn right or a changed package stops new imports at once.
"""

import re
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BusinessRuleError
from app.modules.lms.services import dataset_catalog as catalog

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,80}$")
PROVIDER_TYPES = ("agnohire", "moodle_backup", "swayam", "partner", "other")


def camel(k: str) -> str:
    head, *rest = k.split("_")
    return head + "".join(w.title() for w in rest)


def row(m: Any) -> dict[str, Any]:
    """RowMapping -> camelCase dict with JSON-friendly values."""
    out: dict[str, Any] = {}
    for k, v in dict(m).items():
        if hasattr(v, "isoformat"):
            v = v.isoformat()
        elif v.__class__.__name__ == "UUID":
            v = str(v)
        out[camel(k)] = v
    return out


async def effective_licence(db: AsyncSession, course_id: Any) -> dict[str, Any] | None:
    r = (
        await db.execute(
            text("SELECT * FROM library_licence_evidence WHERE course_id = :c ORDER BY seq DESC LIMIT 1"),
            {"c": course_id},
        )
    ).mappings().first()
    return dict(r) if r else None


def licence_problem(lic: dict[str, Any] | None, today: date | None = None) -> str | None:
    """``None`` when redistribution is currently evidenced and allowed, otherwise a stable code."""
    today = today or date.today()
    if lic is None:
        return "LICENCE_EVIDENCE_MISSING"
    if not lic["redistribution_allowed"]:
        return "LICENCE_REDISTRIBUTION_NOT_ALLOWED"
    if lic.get("valid_from") and lic["valid_from"] > today:
        return "LICENCE_NOT_YET_VALID"
    if lic.get("valid_until") and lic["valid_until"] < today:
        return "LICENCE_EXPIRED"
    return None


async def package_problem(settings: Settings, dataset_key: str, sha256: str) -> str | None:
    """The catalogue must hold exactly this package and consider it import-ready (checksum, structure and, for
    external packages, the platform's malware scan and approval are all part of ``import_ready``)."""
    entries = {e.key: e for e in await catalog.alist_all(settings)}
    e = entries.get(dataset_key)
    if e is None:
        return "PACKAGE_NOT_IN_CATALOGUE"
    if e.kind == catalog.COMBINED:
        return "COMBINED_NOT_SUPPORTED"
    if not e.import_ready:
        return "PACKAGE_NOT_IMPORT_READY"
    if e.sha256 != sha256:
        return "PACKAGE_DIGEST_MISMATCH"
    return None


def require(problem: str | None, message: str) -> None:
    if problem:
        raise BusinessRuleError(f"{message} ({problem})", code=problem)

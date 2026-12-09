"""Test helpers that write the trusted governance store directly (as the schema owner, platform flag on).

Production code writes it only through ``app.modules.platform.governance`` (authenticated platform admin).
Tests that are about OTHER behaviour (import engine, isolation, catalogue) use this shortcut to put a package
into a known trusted state; the platform API itself is covered in ``test_dataset_governance_authority_api``.
"""

import json
import uuid
from pathlib import Path

from app.db.tenant_context import bind_platform
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

Sessions = async_sessionmaker[AsyncSession]
SOURCE = (
    "moodle_backup",
    "backup-0123456789ab",
)  # what tests.test_dataset_governance_units.review() declares


async def platform_admin_id(sessions: Sessions, email: str | None = None) -> uuid.UUID:
    new_id = uuid.uuid4()
    async with sessions() as s:
        await bind_platform(s)
        await s.execute(
            text(
                "INSERT INTO platform_admins (id, email, full_name, password_hash) "
                "VALUES (:i, :e, 'Test Reviewer', 'x')"
            ),
            {"i": new_id, "e": email or f"reviewer-{new_id.hex[:8]}@platform.test"},
        )
        await s.commit()
    return new_id


async def register(
    sessions: Sessions, key: str, admin: uuid.UUID, *, source: tuple[str, str] = SOURCE
) -> None:
    async with sessions() as s:
        await bind_platform(s)
        await s.execute(
            text(
                "INSERT INTO dataset_source_registrations (dataset_key, classification, source_type, "
                "source_reference, reason, registered_by) VALUES (:k, 'external', :t, :r, 'test', :a) "
                "ON CONFLICT (dataset_key) WHERE classification = 'external' DO NOTHING"
            ),
            {"k": key, "t": source[0], "r": source[1], "a": admin},
        )
        await s.commit()


async def record_scan(
    sessions: Sessions, key: str, sha: str, admin: uuid.UUID, status: str = "clean"
) -> uuid.UUID:
    scan_id = uuid.uuid4()
    async with sessions() as s:
        await bind_platform(s)
        await s.execute(
            text(
                "INSERT INTO dataset_scan_records (id, dataset_key, package_sha256, status, scanner_name, "
                "scanner_version, files_scanned, infected_count, evidence, requested_by) VALUES "
                "(:i, :k, :s, :st, 'clamav', 'ClamAV 1.4.0-standin', 12, :n, CAST(:e AS jsonb), :a)"
            ),
            {
                "i": scan_id,
                "k": key,
                "s": sha,
                "st": status,
                "n": 1 if status == "infected" else 0,
                "e": json.dumps({"mode": "extracted-contents", "standIn": True}),
                "a": admin,
            },
        )
        await s.commit()
    return scan_id


async def decide(
    sessions: Sessions,
    key: str,
    sha: str,
    admin: uuid.UUID,
    decision: str,
    *,
    review_sha: str | None = None,
    scan_id: uuid.UUID | None = None,
) -> None:
    async with sessions() as s:
        await bind_platform(s)
        await s.execute(
            text(
                "INSERT INTO dataset_review_decisions (dataset_key, package_sha256, review_sha256, decision, "
                "reason, scan_record_id, reviewer_id, reviewer_email) VALUES "
                "(:k, :s, :r, :d, 'test decision', :sc, :a, 'reviewer@platform.test')"
            ),
            {"k": key, "s": sha, "r": review_sha, "d": decision, "sc": scan_id, "a": admin},
        )
        await s.commit()


async def grant(
    sessions: Sessions,
    root: Path,
    key: str,
    sha: str,
    *,
    decision: str = "approved",
    scan: str = "clean",
) -> uuid.UUID:
    """Registered external source + server scan + authenticated decision for the review.json at ``root``."""
    from app.modules.lms.services import dataset_governance as gov

    record = json.loads((root / key / "review.json").read_text(encoding="utf-8"))
    admin = await platform_admin_id(sessions)
    await register(sessions, key, admin)
    scan_id = await record_scan(sessions, key, sha, admin, scan)
    await decide(
        sessions,
        key,
        sha,
        admin,
        decision,
        review_sha=gov.seal_digest(record),
        scan_id=scan_id if scan == "clean" else None,
    )
    return admin

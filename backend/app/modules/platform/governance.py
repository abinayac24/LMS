"""Platform routes that WRITE the trusted dataset-governance store (migration 0022).

Only an authenticated platform administrator (``require_platform_admin``: the platform identity, never a
tenant user, never a name typed into review.json) may register a package source, run the server-side
malware scan, approve, reject or revoke a package, list the institutions that hold a copy of a revoked
package and quarantine such a copy. Every write is audited in ``platform_audit_events`` and stored in an
append-only table together with the reviewer's id, e-mail, reason and time; history can never be edited.

Approving needs: the key registered as external (so markers cannot be stripped later), every review.json
gate approved, a CLEAN server scan of the exact package SHA-256, and a written reason. The decision is
bound to the package SHA-256 AND to the digest of the review record, so any later change to either one
makes it stale. A revocation blocks future imports at once (the catalogue reads the store on every build
and the worker re-checks right before it imports) and never deletes or edits tenant content.
"""

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.errors import BusinessRuleError, ConflictError, NotFoundError
from app.core.responses import Envelope, ok
from app.db.tenant_context import clear_tenant, switch_tenant
from app.modules.lms.services import dataset_catalog as catalog
from app.modules.lms.services import dataset_governance as gov
from app.modules.lms.services import dataset_trust as trust_store
from app.modules.lms.services import malware_scanner
from app.modules.platform.audit import record_platform_audit
from app.modules.platform.deps import PlatformContext, require_platform_admin

router = APIRouter(prefix="/dataset-governance", tags=["platform-dataset-governance"])
Ctx = Depends(require_platform_admin)
_Reason = Field(min_length=5, max_length=1000)


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class RegisterIn(_In):
    classification: str = Field(pattern="^(external|native)$")
    source_type: str | None = Field(default=None, alias="sourceType", max_length=60)
    source_reference: str | None = Field(default=None, alias="sourceReference", max_length=300)
    reason: str = _Reason


class DecisionIn(_In):
    decision: str = Field(pattern="^(approved|rejected|revoked)$")
    reason: str = _Reason


class QuarantineIn(_In):
    tenant_id: uuid.UUID = Field(alias="tenantId")
    reason: str = _Reason


async def _entry(ctx: PlatformContext, key: str) -> catalog.CatalogEntry:
    entry = await catalog.aget_entry(ctx.settings, key)
    if entry is None:
        raise NotFoundError("Dataset not found")
    return entry


def _review_of(entry: catalog.CatalogEntry) -> tuple[bool, Any]:
    if entry.path is None:
        return False, None
    return gov.read_review(entry.path.parent.parent)


async def _insert(ctx: PlatformContext, sql: str, params: dict[str, Any]) -> uuid.UUID:
    new_id = uuid.uuid4()
    await ctx.db.execute(text(sql), {"id": new_id, **params})
    return new_id


@router.get(
    "", response_model=Envelope[dict[str, Any]], summary="Governance state of every dataset"
)
async def list_governance(ctx: PlatformContext = Ctx) -> dict[str, Any]:
    entries = await catalog.alist_all(ctx.settings)
    rows = [
        {
            "key": e.key,
            "title": e.title,
            "packageSha256": e.sha256,
            "importReady": e.import_ready,
            "problems": list(e.problems),
            "governance": e.governance or {"required": False, "status": "not_required"},
        }
        for e in entries
    ]
    return ok({"datasets": rows})


@router.get(
    "/{key}/history",
    response_model=Envelope[dict[str, Any]],
    summary="Registration, scans and decisions",
)
async def history(key: str, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    await _entry(ctx, key)
    p = {"k": key}
    reg = (
        (
            await ctx.db.execute(
                text(
                    "SELECT classification, source_type, source_reference, reason, registered_at FROM dataset_source_registrations WHERE dataset_key=:k"
                ),
                p,
            )
        )
        .mappings()
        .first()
    )
    scans = (
        (
            await ctx.db.execute(
                text(
                    "SELECT id, package_sha256, status, scanner_name, scanner_version, files_scanned, infected_count, scanned_at FROM dataset_scan_records WHERE dataset_key=:k ORDER BY seq DESC LIMIT 100"
                ),
                p,
            )
        )
        .mappings()
        .all()
    )
    decs = (
        (
            await ctx.db.execute(
                text(
                    "SELECT id, package_sha256, review_sha256, decision, reason, reviewer_id, reviewer_email, decided_at FROM dataset_review_decisions WHERE dataset_key=:k ORDER BY seq DESC LIMIT 200"
                ),
                p,
            )
        )
        .mappings()
        .all()
    )
    return ok(
        {
            "registration": json.loads(json.dumps(dict(reg), default=str)) if reg else None,
            "scans": json.loads(json.dumps([dict(r) for r in scans], default=str)),
            "decisions": json.loads(json.dumps([dict(r) for r in decs], default=str)),
        }
    )


@router.post(
    "/{key}/register",
    response_model=Envelope[dict[str, Any]],
    status_code=201,
    summary="Register the source of a dataset",
)
async def register(key: str, body: RegisterIn, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    entry = await _entry(ctx, key)
    if body.classification == "external" and not (body.source_type and body.source_reference):
        raise BusinessRuleError(
            "An external source needs sourceType and sourceReference.", code="SOURCE_REQUIRED"
        )
    if body.classification == "native" and not entry.sha256:
        raise BusinessRuleError(
            "The package cannot be read, so it cannot be pinned as native.",
            code="PACKAGE_UNREADABLE",
        )
    if body.classification == "native" and entry.governance and entry.governance.get("required"):
        raise BusinessRuleError(
            "This package carries external-source markers; it cannot be classified as native.",
            code="NATIVE_REFUSED",
        )
    try:
        await _insert(
            ctx,
            "INSERT INTO dataset_source_registrations (id, dataset_key, classification, source_type, source_reference, package_sha256, reason, registered_by) "
            "VALUES (:id, :k, :c, :t, :r, :s, :why, :by)",
            {
                "k": key,
                "c": body.classification,
                "t": body.source_type,
                "r": body.source_reference,
                "s": entry.sha256 if body.classification == "native" else None,
                "why": body.reason,
                "by": ctx.admin_id,
            },
        )
    except IntegrityError as exc:
        await ctx.db.rollback()
        raise ConflictError(
            "This dataset key is already registered (registrations are permanent).",
            code="ALREADY_REGISTERED",
        ) from exc
    await record_platform_audit(
        ctx.db,
        action="platform.dataset_governance.registered",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="dataset",
        metadata={
            "key": key,
            "classification": body.classification,
            "sourceType": body.source_type,
        },
    )
    await ctx.db.commit()
    return ok({"key": key, "classification": body.classification})


@router.post(
    "/{key}/scan",
    response_model=Envelope[dict[str, Any]],
    summary="Run the offline malware scan on the package contents",
)
async def scan(key: str, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    entry = await _entry(ctx, key)
    if entry.path is None or not entry.sha256:
        raise BusinessRuleError("The package cannot be read.", code="PACKAGE_UNREADABLE")
    sha = entry.sha256
    result = await malware_scanner.scan_package(Path(entry.path), ctx.settings)
    again = await catalog.aget_entry(ctx.settings, key)
    if again is None or again.sha256 != sha:  # the file changed while it was being scanned
        result = malware_scanner.ScanResult(
            malware_scanner.INCONCLUSIVE,
            result.scanner_name,
            result.scanner_version,
            evidence={"reason": "the package changed during the scan"},
        )
    scan_id = await _insert(
        ctx,
        "INSERT INTO dataset_scan_records (id, dataset_key, package_sha256, status, scanner_name, scanner_version, files_scanned, infected_count, evidence, requested_by) "
        "VALUES (:id, :k, :s, :st, :n, :v, :f, :i, CAST(:e AS jsonb), :by)",
        {
            "k": key,
            "s": sha,
            "st": result.status,
            "n": result.scanner_name,
            "v": result.scanner_version,
            "f": result.files_scanned,
            "i": result.infected_count,
            "e": json.dumps(result.evidence),
            "by": ctx.admin_id,
        },
    )
    await record_platform_audit(
        ctx.db,
        action="platform.dataset_governance.scanned",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="dataset",
        outcome="success" if result.clean else "denied",
        metadata={
            "key": key,
            "scanId": str(scan_id),
            "status": result.status,
            "scanner": result.scanner_name,
        },
    )
    await ctx.db.commit()
    return ok(
        {
            "scanId": str(scan_id),
            "status": result.status,
            "scanner": result.scanner_name,
            "scannerVersion": result.scanner_version,
            "filesScanned": result.files_scanned,
            "infectedCount": result.infected_count,
            "evidence": result.evidence,
            "packageSha256": sha,
        }
    )


@router.post(
    "/{key}/decision",
    response_model=Envelope[dict[str, Any]],
    status_code=201,
    summary="Approve, reject or revoke a package",
)
async def decide(key: str, body: DecisionIn, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    entry = await _entry(ctx, key)
    if not entry.sha256:
        raise BusinessRuleError("The package cannot be read.", code="PACKAGE_UNREADABLE")
    g = entry.governance or {}
    trust = await trust_store.load(ctx.settings)
    if not g.get("required") or key not in trust.registrations:
        raise BusinessRuleError(
            "Register the source of this package (external) before reviewing it.",
            code="SOURCE_NOT_REGISTERED",
        )
    present, review = _review_of(entry)
    scan_id: uuid.UUID | None = None
    review_sha: str | None = gov.seal_digest(review) if isinstance(review, dict) else None
    if body.decision == "approved":
        gates = g.get("gates", {})
        open_gates = [n for n, s in gates.items() if n != "approval" and s != gov.STATUS_APPROVED]
        if (
            not present
            or g.get("status") in (gov.STATUS_INVALID, gov.STATUS_STALE)
            or open_gates
            or review_sha is None
        ):
            raise BusinessRuleError(
                "Every review gate and a clean server scan are required before approval. Open: "
                + (", ".join(open_gates) or g.get("status", "review")),
                code="GATES_NOT_APPROVED",
            )
        scan_row = trust.scans.get((key, entry.sha256))
        if scan_row is None or scan_row.get("status") != "clean":
            raise BusinessRuleError(
                "A clean server malware scan of this exact package is required.",
                code="SCAN_REQUIRED",
            )
        scan_id = uuid.UUID(str(scan_row["id"]))
    elif (
        body.decision == "revoked"
        and (trust.decisions.get(key) or {}).get("decision") != "approved"
    ):
        raise BusinessRuleError("Only an approved package can be revoked.", code="NOT_APPROVED")
    decision_id = await _insert(
        ctx,
        "INSERT INTO dataset_review_decisions (id, dataset_key, package_sha256, review_sha256, decision, reason, scan_record_id, reviewer_id, reviewer_email) "
        "VALUES (:id, :k, :s, :r, :d, :why, :scan, :rid, :em)",
        {
            "k": key,
            "s": entry.sha256,
            "r": review_sha,
            "d": body.decision,
            "why": body.reason,
            "scan": scan_id,
            "rid": ctx.admin_id,
            "em": ctx.admin_email,
        },
    )
    await record_platform_audit(
        ctx.db,
        action=f"platform.dataset_governance.{body.decision}",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="dataset",
        metadata={"key": key, "decisionId": str(decision_id), "packageSha256": entry.sha256},
    )
    await ctx.db.commit()
    return ok(
        {"decisionId": str(decision_id), "decision": body.decision, "reviewer": ctx.admin_email}
    )


async def _revoked_shas(ctx: PlatformContext, key: str) -> set[str]:
    rows = await ctx.db.execute(
        text(
            "SELECT DISTINCT package_sha256 FROM dataset_review_decisions WHERE dataset_key=:k AND decision IN ('revoked','rejected')"
        ),
        {"k": key},
    )
    return {r[0] for r in rows}


@router.get(
    "/{key}/affected",
    response_model=Envelope[dict[str, Any]],
    summary="Institutions holding a copy of a revoked or rejected package",
)
async def affected(key: str, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    shas = await _revoked_shas(ctx, key)
    out: list[dict[str, Any]] = []
    if shas:
        tenants = (await ctx.db.execute(text("SELECT id, name FROM tenants ORDER BY name"))).all()
        for tid, name in tenants:
            await switch_tenant(ctx.db, tid)
            rows = (
                await ctx.db.execute(
                    text(
                        "SELECT i.id, i.package_sha256, i.status, i.course_id, c.status AS course_status, "
                        "(SELECT d.action FROM dataset_quarantines d WHERE d.course_id = c.id "
                        "ORDER BY d.seq DESC LIMIT 1) AS q_action "
                        "FROM dataset_setup_items i LEFT JOIN courses c ON c.id = i.course_id "
                        "WHERE i.dataset_key = :k AND i.package_sha256 = ANY(:shas)"
                    ),
                    {"k": key, "shas": list(shas)},
                )
            ).all()
            out.extend(
                {
                    "tenantId": str(tid),
                    "institution": name,
                    "itemId": str(r[0]),
                    "packageSha256": r[1],
                    "importStatus": r[2],
                    "courseId": str(r[3]) if r[3] else None,
                    "courseStatus": r[4],
                    "quarantined": r[5] == "quarantined",
                }
                for r in rows
            )
        await clear_tenant(ctx.db)
    return ok({"key": key, "revokedPackageSha256": sorted(shas), "copies": out})


async def _quarantine_rows(ctx: PlatformContext, key: str, shas: set[str]) -> list[Any]:
    return list(
        (
            await ctx.db.execute(
                text(
                    "SELECT i.course_id, c.status, i.package_sha256, "
                    "(SELECT d.action FROM dataset_quarantines d WHERE d.course_id = c.id "
                    "ORDER BY d.seq DESC LIMIT 1) AS q_action "
                    "FROM dataset_setup_items i JOIN courses c ON c.id = i.course_id "
                    "WHERE i.dataset_key = :k AND i.package_sha256 = ANY(:shas)"
                ),
                {"k": key, "shas": list(shas)},
            )
        ).all()
    )


@router.post(
    "/{key}/quarantine",
    response_model=Envelope[dict[str, Any]],
    summary="Quarantine one institution's copy of a revoked package",
)
async def quarantine(key: str, body: QuarantineIn, ctx: PlatformContext = Ctx) -> dict[str, Any]:
    """Archives the institution's course made from a revoked/rejected package and records a persistent
    quarantine (migration 0023). While it stands, a database trigger refuses any status other than
    ``archived`` for that course, so neither the restore nor the publish endpoint (nor SQL) can bring it back;
    only ``release-quarantine`` by a platform administrator lifts it. Nothing is deleted. Explicit,
    per institution, audited."""
    shas = await _revoked_shas(ctx, key)
    if not shas:
        raise BusinessRuleError(
            "This dataset has no revoked or rejected package.", code="NOT_REVOKED"
        )
    await switch_tenant(ctx.db, body.tenant_id)
    rows = await _quarantine_rows(ctx, key, shas)
    if not rows:
        await clear_tenant(ctx.db)
        raise NotFoundError("This institution holds no copy of a revoked package of this dataset.")
    changed: list[dict[str, str]] = []
    already = 0
    for course_id, status, sha, q_action in rows:
        if q_action == "quarantined":
            already += 1
            continue
        if status != "archived":
            await ctx.db.execute(
                text("UPDATE courses SET status='archived' WHERE id=:c"), {"c": course_id}
            )
        await ctx.db.execute(
            text(
                "INSERT INTO dataset_quarantines (tenant_id, course_id, dataset_key, package_sha256, action, reason, actor_admin_id) "
                "VALUES (:t, :c, :k, :s, 'quarantined', :why, :a)"
            ),
            {
                "t": body.tenant_id,
                "c": course_id,
                "k": key,
                "s": sha,
                "why": body.reason,
                "a": ctx.admin_id,
            },
        )
        changed.append({"courseId": str(course_id), "from": status})
    await clear_tenant(ctx.db)
    await record_platform_audit(
        ctx.db,
        action="platform.dataset_governance.quarantined",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="dataset",
        tenant_id=body.tenant_id,
        metadata={"key": key, "reason": body.reason, "courses": changed},
    )
    await ctx.db.commit()
    return ok({"quarantined": changed, "alreadyQuarantined": already})


@router.post(
    "/{key}/release-quarantine",
    response_model=Envelope[dict[str, Any]],
    summary="Lift the quarantine of one institution's copy (the course stays archived)",
)
async def release_quarantine(
    key: str, body: QuarantineIn, ctx: PlatformContext = Ctx
) -> dict[str, Any]:
    """The only way to lift a quarantine. It appends a ``released`` row; the course remains archived until
    the institution restores it itself. Requires the platform administrator and a written reason."""
    await switch_tenant(ctx.db, body.tenant_id)
    shas = {
        r[0]
        for r in (
            await ctx.db.execute(
                text(
                    "SELECT DISTINCT package_sha256 FROM dataset_setup_items WHERE dataset_key = :k"
                ),
                {"k": key},
            )
        )
    }
    rows = (
        [r for r in await _quarantine_rows(ctx, key, shas) if r[3] == "quarantined"] if shas else []
    )
    if not rows:
        await clear_tenant(ctx.db)
        raise NotFoundError("This institution has no quarantined copy of this dataset.")
    for course_id, _status, sha, _q in rows:
        await ctx.db.execute(
            text(
                "INSERT INTO dataset_quarantines (tenant_id, course_id, dataset_key, package_sha256, action, reason, actor_admin_id) "
                "VALUES (:t, :c, :k, :s, 'released', :why, :a)"
            ),
            {
                "t": body.tenant_id,
                "c": course_id,
                "k": key,
                "s": sha,
                "why": body.reason,
                "a": ctx.admin_id,
            },
        )
    await clear_tenant(ctx.db)
    await record_platform_audit(
        ctx.db,
        action="platform.dataset_governance.quarantine_released",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="dataset",
        tenant_id=body.tenant_id,
        metadata={"key": key, "reason": body.reason, "courses": [str(r[0]) for r in rows]},
    )
    await ctx.db.commit()
    return ok({"released": [str(r[0]) for r in rows]})


@router.get(
    "/quarantines",
    response_model=Envelope[dict[str, Any]],
    summary="Every quarantined institution copy, with its append-only history (read-only)",
)
async def list_quarantines(ctx: PlatformContext = Ctx) -> dict[str, Any]:
    """Across institutions, one tenant at a time: the quarantine log grouped per course copy. Read-only: nothing here
    restores, publishes or deletes a course; release stays the explicit ``release-quarantine`` action."""
    copies: list[dict[str, Any]] = []
    tenants = (await ctx.db.execute(text("SELECT id, name FROM tenants ORDER BY name"))).all()
    for tid, name in tenants:
        await switch_tenant(ctx.db, tid)
        rows = (
            await ctx.db.execute(
                text(
                    "SELECT q.course_id, q.dataset_key, q.package_sha256, q.action, q.reason, q.created_at, "
                    "a.email, c.code, c.title, c.status "
                    "FROM dataset_quarantines q "
                    "LEFT JOIN courses c ON c.id = q.course_id "
                    "LEFT JOIN platform_admins a ON a.id = q.actor_admin_id "
                    "ORDER BY q.seq"
                )
            )
        ).all()
        grouped: dict[uuid.UUID, dict[str, Any]] = {}
        for course_id, key, sha, action, reason, at, email, code, title, status in rows:
            copy = grouped.setdefault(
                course_id,
                {
                    "tenantId": str(tid),
                    "institution": name,
                    "courseId": str(course_id),
                    "courseCode": code,
                    "courseTitle": title,
                    "courseStatus": status,
                    "datasetKey": key,
                    "packageSha256": sha,
                    "history": [],
                },
            )
            copy["history"].append(
                {
                    "action": action,
                    "reason": reason,
                    "actor": email,
                    "at": at.isoformat() if at else None,
                }
            )
            copy["state"] = "quarantined" if action == "quarantined" else "released"
        for copy in grouped.values():
            last = copy["history"][-1]
            copy["latest"] = last
        copies.extend(grouped.values())
    await clear_tenant(ctx.db)
    copies.sort(
        key=lambda c: (c["state"] != "quarantined", c["institution"], c["courseCode"] or "")
    )
    return ok(
        {
            "copies": copies,
            "quarantined": sum(1 for c in copies if c["state"] == "quarantined"),
            "released": sum(1 for c in copies if c["state"] == "released"),
        }
    )

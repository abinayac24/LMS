"""Institution-facing Course Library: browse the platform's published catalogue, preview, select and import.

* The catalogue is PLATFORM data, identical for every institution; the database only lets a tenant read published
  entries (RLS), and writes nothing global. What is tenant-owned is ``library_selections`` (forced RLS) and the import
  itself, which is the existing Dataset Setup pipeline: the course lands in THIS institution's tables as a DRAFT,
  tracked in its own ``dataset_setup_items`` / ``dataset_setup_runs``.
* Permission: ``course.create`` to browse (same as Dataset Setup); selecting / importing / deciding on updates also
  needs ``course.content.manage``. Reads are not audited; every change is.
* Nothing is imported by browsing or selecting. The licence and package gates are re-checked at import time.
"""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import BusinessRuleError, ConflictError, NotFoundError, ServiceUnavailableError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.library import service as svc
from app.modules.lms.files import storage_for
from app.modules.lms.services import dataset_catalog as catalog
from app.modules.lms.services import dataset_setup as setup_service
from app.queue.jobs import enqueue

router = APIRouter(tags=["lms-library"])

BASE = """
SELECT c.id, c.slug, c.title, c.summary, c.subject, c.category, c.language, c.level, c.course_type, c.tags,
       c.owner_attribution, p.key AS provider_key, p.name AS provider_name, p.provider_type, p.attribution_text,
       v.id AS version_id, v.version_label, v.dataset_key, v.structure_summary, v.published_at AS version_published_at,
       s.id AS selection_id, s.status AS selection_status, s.version_id AS selected_version_id, s.update_decision,
       s.update_version_id, i.status AS import_status, i.course_id AS imported_course_id, i.error_code AS import_error_code,
       i.error_message AS import_error_message
FROM library_courses c
JOIN library_providers p ON p.id = c.provider_id
JOIN library_course_versions v ON v.course_id = c.id AND v.status = 'published'
LEFT JOIN library_selections s ON s.course_id = c.id AND s.status <> 'withdrawn'
LEFT JOIN dataset_setup_items i ON i.dataset_key = COALESCE(s.dataset_key, v.dataset_key) AND i.domain = 'courses'
"""


@asynccontextmanager
async def _ready(ctx: AuthContext) -> AsyncIterator[None]:
    try:
        yield
    except ProgrammingError as exc:
        await ctx.db.rollback()
        if "library_" in str(exc):
            raise ServiceUnavailableError(
                "The Course Library is not available yet: the database update has not been applied.",
                code="LIBRARY_NOT_READY",
            ) from None
        raise


def _shape(r: Any) -> dict[str, Any]:
    d = svc.row(r)
    selected = d.get("selectionId") is not None
    update_available = selected and d.get("selectedVersionId") != d.get("versionId")
    decided = d.get("updateVersionId") == d.get("versionId") and d.get("updateDecision") in ("accepted", "deferred", "declined")
    d["institution"] = {
        "selected": selected,
        "selectionStatus": d.pop("selectionStatus", None),
        "importStatus": d.pop("importStatus", None) or ("not_imported" if selected else None),
        "importedCourseId": d.pop("importedCourseId", None),
        "importErrorCode": d.pop("importErrorCode", None),
        "importErrorMessage": d.pop("importErrorMessage", None),
        "updateAvailable": bool(update_available),
        "updateDecision": (d.get("updateDecision") if decided else ("pending" if update_available else "none")),
    }
    for k in ("selectionId", "selectedVersionId", "updateDecision", "updateVersionId"):
        d.pop(k, None)
    return d


async def _published(ctx: AuthContext, course_id: uuid.UUID) -> dict[str, Any]:
    r = (await ctx.db.execute(text(BASE + " WHERE c.id = :c"), {"c": course_id})).mappings().first()
    if r is None:
        raise NotFoundError("Course not found in the library.")  # unpublished / archived / unknown: all the same
    return dict(r)


@router.get("/library/facets", response_model=Envelope[dict[str, Any]], summary="Filter values present in the published library")
async def facets(ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))) -> dict[str, Any]:
    async with _ready(ctx):
        rows = (await ctx.db.execute(text(
            "SELECT c.subject, c.language, c.level, c.course_type, p.key AS pkey, p.name AS pname "
            "FROM library_courses c JOIN library_providers p ON p.id=c.provider_id "
            "JOIN library_course_versions v ON v.course_id=c.id AND v.status='published'"))).mappings().all()
    uniq = lambda k: sorted({r[k] for r in rows if r[k]})  # noqa: E731
    return ok({"subjects": uniq("subject"), "languages": uniq("language"), "levels": uniq("level"),
               "courseTypes": uniq("course_type"),
               "providers": [{"key": k, "name": n} for k, n in sorted({(r["pkey"], r["pname"]) for r in rows})]})


@router.get("/library/courses", response_model=Envelope[list[dict[str, Any]]], summary="Browse the shared course library")
async def browse(
    q: str | None = Query(default=None, max_length=100),
    subject: str | None = Query(default=None, max_length=100),
    language: str | None = Query(default=None, max_length=10),
    level: str | None = Query(default=None, max_length=50),
    provider: str | None = Query(default=None, max_length=63),
    course_type: str | None = Query(default=None, alias="courseType", max_length=30),
    imported: str | None = Query(default=None, pattern="^(yes|no)$"),
    page: int = Query(default=1, ge=1, le=1000),
    page_size: int = Query(default=24, alias="pageSize", ge=1, le=100),
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    where = (
        "WHERE (CAST(:q AS text) IS NULL OR c.title ILIKE '%'||:q||'%' OR c.summary ILIKE '%'||:q||'%' OR :q = ANY(c.tags)) "
        "AND (CAST(:subject AS text) IS NULL OR c.subject=:subject) AND (CAST(:language AS text) IS NULL OR c.language=:language) "
        "AND (CAST(:level AS text) IS NULL OR c.level=:level) AND (CAST(:provider AS text) IS NULL OR p.key=:provider) "
        "AND (CAST(:ct AS text) IS NULL OR c.course_type=:ct) "
        "AND (CAST(:imp AS text) IS NULL OR (:imp='yes') = (i.status IS NOT NULL))"
    )
    params = {"q": q, "subject": subject, "language": language, "level": level, "provider": provider, "ct": course_type, "imp": imported}
    async with _ready(ctx):
        total = (await ctx.db.execute(text("SELECT count(*) FROM (" + BASE + where + ") t"), params)).scalar_one()
        rows = (await ctx.db.execute(text(BASE + where + " ORDER BY c.title LIMIT :lim OFFSET :off"),
                                     {**params, "lim": page_size, "off": (page - 1) * page_size})).mappings().all()
    return {"data": [_shape(r) for r in rows], "meta": {"total": total, "page": page, "pageSize": page_size}}


@router.get("/library/courses/{course_id}", response_model=Envelope[dict[str, Any]], summary="Course details, licence terms and structure preview")
async def detail(course_id: uuid.UUID, request: Request, ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))) -> dict[str, Any]:
    async with _ready(ctx):
        r = await _published(ctx, course_id)
        full = (await ctx.db.execute(text("SELECT description FROM library_courses WHERE id=:c"), {"c": course_id})).scalar_one()
        lic = await svc.effective_licence(ctx.db, course_id)
        versions = (await ctx.db.execute(text("SELECT id, version_label, status, release_notes, published_at FROM library_course_versions WHERE course_id=:c AND status IN ('published','superseded') ORDER BY created_at DESC"), {"c": course_id})).mappings().all()
    out = _shape(r)
    out["description"] = full
    out["versions"] = [svc.row(v) for v in versions]
    out["licence"] = None if lic is None else {k: svc.row(lic).get(k) for k in (
        "licenceName", "licenceUrl", "rightsHolder", "redistributionAllowed", "commercialUseAllowed", "modificationAllowed",
        "attributionRequired", "usageRestrictions", "validFrom", "validUntil")}
    out["licenceProblem"] = svc.licence_problem(lic)
    entry = {e.key: e for e in await catalog.alist_all(request.app.state.settings)}.get(r["dataset_key"])
    out["preview"] = None if entry is None else {
        "counts": entry.counts, "objectives": list(entry.objectives), "outline": list(entry.outline),
        "importReady": entry.import_ready, "problems": list(entry.problems), "resourceTypes": list(entry.content_types)}
    return ok(out)


@router.post("/library/courses/{course_id}/select", response_model=Envelope[dict[str, Any]], dependencies=[Depends(write_rate_limit)], summary="Choose this course for the institution (imports nothing)")
async def select(course_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    async with _ready(ctx):
        r = await _published(ctx, course_id)
        sid = (await ctx.db.execute(text(
            "INSERT INTO library_selections (tenant_id, course_id, version_id, dataset_key, selected_by) "
            "VALUES (:t,:c,:v,:k,:u) ON CONFLICT (tenant_id, course_id) DO UPDATE SET status='selected' "
            "WHERE library_selections.status='withdrawn' RETURNING id"),
            {"t": ctx.tenant_id, "c": course_id, "v": r["version_id"], "k": r["dataset_key"], "u": ctx.user_id})).scalar()
        if sid is not None:
            await audit(ctx, "lms.library.selected", "library_selection", sid, {"course": str(course_id), "version": r["version_label"]})
        await ctx.db.commit()
        return ok(_shape(await _published(ctx, course_id)))


@router.delete("/library/courses/{course_id}/select", response_model=Envelope[dict[str, Any]], dependencies=[Depends(write_rate_limit)], summary="Withdraw the selection (an imported course is untouched)")
async def unselect(course_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    async with _ready(ctx):
        sel = (await ctx.db.execute(text("SELECT id, dataset_key FROM library_selections WHERE course_id=:c AND status<>'withdrawn' FOR UPDATE"), {"c": course_id})).mappings().first()
        if sel is None:
            raise NotFoundError("This course is not selected.")
        started = (await ctx.db.execute(text("SELECT 1 FROM dataset_setup_items WHERE dataset_key=:k AND domain='courses'"), {"k": sel["dataset_key"]})).first()
        if started:
            raise ConflictError("The import was already requested; manage the imported course instead.", code="IMPORT_STARTED")
        await ctx.db.execute(text("UPDATE library_selections SET status='withdrawn' WHERE id=:i"), {"i": sel["id"]})
        await audit(ctx, "lms.library.selection_withdrawn", "library_selection", sel["id"], {"course": str(course_id)})
        await ctx.db.commit()
    return ok({"withdrawn": True})


@router.post("/library/courses/{course_id}/import", response_model=Envelope[dict[str, Any]], status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(write_rate_limit)], summary="Import this course into THIS institution as a draft (also the retry)")
async def import_course(course_id: uuid.UUID, request: Request, ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    settings = request.app.state.settings
    async with _ready(ctx):
        r = await _published(ctx, course_id)
        svc.require(svc.licence_problem(await svc.effective_licence(ctx.db, course_id)), "Redistribution rights are not currently evidenced")
        svc.require(await svc.package_problem(settings, r["dataset_key"], await _published_sha(ctx, r["version_id"])), "The package cannot be imported")
        if r["import_status"] == "completed":
            raise ConflictError("This course was already imported into this institution.", code="ALREADY_IMPORTED")
        setup = await setup_service.get_setup(ctx, lock=True)
        mode_changed = False
        if setup is None or setup.courses_mode not in setup_service.WITH_DEFAULT:
            coding = setup.coding_mode if setup is not None else "manual"
            await setup_service.save_config(ctx, "both", coding, setup.version if setup is not None else None)
            mode_changed = True
        sid = (await ctx.db.execute(text(
            "INSERT INTO library_selections (tenant_id, course_id, version_id, dataset_key, selected_by, status) "
            "VALUES (:t,:c,:v,:k,:u,'import_requested') ON CONFLICT (tenant_id, course_id) DO UPDATE SET status='import_requested' RETURNING id"),
            {"t": ctx.tenant_id, "c": course_id, "v": r["version_id"], "k": r["dataset_key"], "u": ctx.user_id})).scalar_one()
        failed = r["import_status"] in ("failed",)
        scheduled = await setup_service.schedule_default_courses(ctx, storage_for(request), settings, only_failed=failed, keys=[r["dataset_key"]])
        await audit(ctx, "lms.library.import_requested", "library_selection", sid,
                    {"course": str(course_id), "version": r["version_label"], "retry": failed, "setupModeChanged": mode_changed})
        await ctx.db.commit()
    for item_id, attempt in scheduled:
        await enqueue(request.app, "run_dataset_setup_item", str(ctx.tenant_id), str(item_id), job_id=f"dataset-setup:{item_id}:{attempt}")
    async with _ready(ctx):
        out = _shape(await _published(ctx, course_id))
    out["queued"] = len(scheduled)
    return ok(out)


async def _published_sha(ctx: AuthContext, version_id: Any) -> str:
    return str((await ctx.db.execute(text("SELECT package_sha256 FROM library_course_versions WHERE id=:v"), {"v": version_id})).scalar_one())


class UpdateDecisionIn(CamelModel):
    decision: str = Field(pattern="^(accepted|deferred|declined)$")


@router.post("/library/courses/{course_id}/update-decision", response_model=Envelope[dict[str, Any]], dependencies=[Depends(write_rate_limit)], summary="Record this institution's decision about a newer release")
async def update_decision(course_id: uuid.UUID, body: UpdateDecisionIn, ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))) -> dict[str, Any]:
    await ctx.authz.require(P.COURSE_CONTENT_MANAGE)
    async with _ready(ctx):
        r = await _published(ctx, course_id)
        if r["selection_id"] is None or r["selected_version_id"] == r["version_id"]:
            raise BusinessRuleError("There is no newer release for this institution to decide on.", code="NO_UPDATE_AVAILABLE")
        await ctx.db.execute(text(
            "UPDATE library_selections SET update_decision=:d, update_version_id=:v, decided_by=:u, decided_at=now() WHERE id=:i"),
            {"d": body.decision, "v": r["version_id"], "u": ctx.user_id, "i": r["selection_id"]})
        await audit(ctx, "lms.library.update_decision", "library_selection", r["selection_id"], {"decision": body.decision, "version": r["version_label"]})
        await ctx.db.commit()
        out = _shape(await _published(ctx, course_id))
    out["nextStep"] = ("Use Dataset Setup > update to import the newer release as a separate draft copy; the existing course is never changed."
                       if body.decision == "accepted" else None)
    return ok(out)


@router.get("/library/imports", response_model=Envelope[list[dict[str, Any]]], summary="This institution's selections and imports from the library")
async def my_imports(ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE))) -> dict[str, Any]:
    async with _ready(ctx):
        rows = (await ctx.db.execute(text(BASE + " WHERE s.id IS NOT NULL ORDER BY s.created_at DESC"))).mappings().all()
    return ok([_shape(r) for r in rows])

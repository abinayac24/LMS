"""Dataset Catalogue API: the platform's approved dataset packages, the same for every institution.

* The catalogue is PLATFORM data (``services/dataset_catalog``): it is read from the dataset folder
  and is never filtered by, or stored under, a tenant. What differs per institution is only the
  ``institution`` block of each entry (has THIS college imported it?), read from the tenant's own
  ``dataset_setup_items`` rows under RLS.
* Listing here imports nothing. "Available in the catalogue" never means "imported": use Dataset
  Setup (``/dataset-setup``) to start an import into this institution.
* Permission: the same as Dataset Setup (``course.create``), so any institution administrator who
  can use Dataset Setup can browse the catalogue. Reads are not audited.
"""

import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import Field

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import NotFoundError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel
from app.modules.lms.services import dataset_catalog as catalog
from app.modules.lms.services import dataset_providers as providers
from app.modules.lms.services import dataset_setup as setup_service

router = APIRouter(tags=["lms-dataset-catalog"])

LIST_DESCRIPTION_CHARS = 280


def _native_providers() -> frozenset[str]:
    return frozenset(
        p.name for p in providers.all_providers() if p.native_pipeline and providers.CAP_IMPORT in p.capabilities
    )


class ProviderOut(CamelModel):
    name: str
    label: str
    domains: list[str]
    capabilities: list[str]
    import_supported: bool


@router.get(
    "/dataset-providers",
    response_model=Envelope[list[ProviderOut]],
    summary="Registered dataset providers and what each can do (read-only)",
)
async def list_providers(
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    native = _native_providers()
    return ok(
        [
            {
                "name": p.name,
                "label": p.label,
                "domains": list(p.domains),
                "capabilities": sorted(p.capabilities),
                "importSupported": p.name in native,
            }
            for p in providers.all_providers()
        ],
        {"note": "Only providers that run through the built-in import pipeline can import."},
    )


class IssueOut(CamelModel):
    code: str
    message: str
    path: str | None = None


class ProblemOut(CamelModel):
    code: str
    message: str


class ValidationOut(CamelModel):
    status: Literal["valid", "invalid", "not_checked"]
    checks: str = "Package structure and manifest (the same checks as an import)"
    issues: list[IssueOut]


class ChecksumOut(CamelModel):
    status: Literal["verified", "mismatch", "missing", "invalid", "not_checked"]
    sha256: str | None = None


class ContentTypeOut(CamelModel):
    key: str
    label: str
    count: int


class CountsOut(CamelModel):
    modules: int
    sections: int
    lessons: int
    file_resources: int
    link_resources: int


class VersionOut(CamelModel):
    version: str | None = None
    filename: str
    current: bool
    size_bytes: int | None = None
    sha256: str | None = None


class OutlineModuleOut(CamelModel):
    title: str
    sections: int
    lessons: int


class ComponentStateOut(CamelModel):
    key: str
    title: str
    status: Literal["not_imported", "queued", "processing", "imported", "failed"]


class InstitutionStateOut(CamelModel):
    """This institution's own state of the dataset (tenant-bound, from its Dataset Setup rows)."""

    status: Literal["not_imported", "queued", "processing", "imported", "failed", "partial"]
    item_id: uuid.UUID | None = None
    error_code: str | None = None
    error_message: str | None = None
    course_id: uuid.UUID | None = None
    course_code: str | None = None
    course_title: str | None = None
    course_removed: bool = False
    update_available: bool = False
    updated_at: datetime | None = None
    components: list[ComponentStateOut] | None = None


class ComponentOut(CamelModel):
    """A component of a combined dataset (a reference to another catalogue entry)."""

    key: str
    title: str
    version: str | None = None
    declared_version: str | None = None
    available: bool = False


class CatalogEntryOut(CamelModel):
    key: str
    domain: str
    title: str
    course_code: str | None = None
    description: str | None = None
    subject: str | None = None
    level: str | None = None
    tags: list[str]
    version: str | None = None
    format_version: str | None = None
    duration: str | None = None
    size_bytes: int | None = None
    availability: Literal["available", "unavailable"]
    import_ready: bool
    checksum: ChecksumOut
    validation: ValidationOut
    category: str | None = None
    provider: str = "native_course"
    provider_label: str | None = None
    kind: Literal["dataset", "combined"] = "dataset"
    domains: list[str] = []
    capabilities: list[str] = []
    #: what the entry's provider declares it can do, even while this entry is not import-ready
    provider_capabilities: list[str] = []
    #: False when the platform has no working importer for this provider/domain (listing only)
    import_supported: bool = False
    dependencies: list[str] = []
    components: list[ComponentOut] = []
    problems: list[ProblemOut]
    counts: CountsOut | None = None
    content_types: list[ContentTypeOut]
    institution: InstitutionStateOut | None = None
    #: where an externally sourced package came from (None for the platform's own packages)
    source: dict[str, str] | None = None
    #: governance of externally sourced packages (``dataset_governance``): status, per-gate state, errors and
    #: the review summary (rights, scan, privacy, unsupported items, incomplete-conversion flag).
    #: Native packages report ``{"required": false, "status": "not_required"}``.
    governance: dict[str, Any] = Field(default_factory=lambda: {"required": False, "status": "not_required", "approved": True})


class CatalogDetailOut(CatalogEntryOut):
    summary: str | None = None
    filename: str | None = None
    generator: str | None = None
    exported_at: str | None = None
    objectives: list[str]
    outline: list[OutlineModuleOut]
    versions: list[VersionOut]


def _entry_dict(
    e: catalog.CatalogEntry,
    states: dict[str, dict[str, Any]] | None,
    *,
    detail: bool,
    by_key: dict[str, catalog.CatalogEntry] | None = None,
) -> dict[str, Any]:
    description = e.description
    if not detail and description and len(description) > LIST_DESCRIPTION_CHARS:
        description = description[: LIST_DESCRIPTION_CHARS - 1].rstrip() + "…"
    provider_info = providers.info(e.provider)
    state: dict[str, Any] | None = None
    if states is not None:
        state = states.get(e.key) or {"status": "not_imported"}
    out: dict[str, Any] = {
        "key": e.key,
        "domain": e.domain,
        "title": e.title,
        "courseCode": e.course_code,
        "description": description,
        "subject": e.subject,
        "level": e.level,
        "tags": list(e.tags),
        "version": e.version,
        "formatVersion": e.format_version,
        "duration": e.duration,
        "sizeBytes": e.size_bytes,
        "availability": "available" if e.import_ready else "unavailable",
        "importReady": e.import_ready,
        "checksum": {"status": e.checksum, "sha256": e.sha256},
        "validation": {"status": e.validation, "issues": list(e.issues)},
        "problems": [
            {"code": c, "message": catalog.PROBLEM_MESSAGES.get(c, c)} for c in e.problems
        ],
        "counts": e.counts,
        "contentTypes": list(e.content_types),
        "institution": state,
        "source": e.source,
        "governance": e.governance or {"required": False, "status": "not_required", "approved": True},
        "category": e.category,
        "provider": e.provider,
        "providerLabel": provider_info.label if provider_info else None,
        "kind": e.kind,
        "domains": list(e.domains or (e.domain,)),
        "capabilities": list(e.capabilities),
        "providerCapabilities": list(provider_info.capabilities) if provider_info else [],
        "importSupported": providers.import_problem(e.provider, e.domain) is None
        if e.kind != "combined"
        else bool(e.components)
        and all(
            bool(by_key and c["key"] in by_key and by_key[c["key"]].provider in _native_providers())
            for c in e.components
        ),
        "dependencies": list(e.dependencies),
        "components": [
            {
                "key": c["key"],
                "title": by_key[c["key"]].title if by_key and c["key"] in by_key else c["key"],
                "version": by_key[c["key"]].version if by_key and c["key"] in by_key else None,
                "declaredVersion": c.get("version"),
                "available": bool(by_key and c["key"] in by_key and by_key[c["key"]].import_ready),
            }
            for c in e.components
        ],
    }
    if detail:
        out.update(
            {
                "summary": e.summary,
                "filename": e.filename,
                "generator": e.generator,
                "exportedAt": e.exported_at,
                "objectives": list(e.objectives),
                "outline": list(e.outline),
                "versions": list(e.versions),
            }
        )
    return out


def _matches(e: catalog.CatalogEntry, q: str) -> bool:
    haystack = " ".join(
        [e.key, e.title, e.course_code or "", e.subject or "", e.level or "", e.description or "", e.category or ""]
        + list(e.tags)
    ).casefold()
    return all(term in haystack for term in q.casefold().split())


@router.get(
    "/dataset-catalog",
    response_model=Envelope[list[CatalogEntryOut]],
    summary="The platform's dataset catalogue (identical for every institution)",
)
async def list_catalog(
    request: Request,
    q: str | None = Query(default=None, max_length=100, description="Search title, code, subject"),
    domain: Literal["courses", "coding"] = "courses",
    subject: str | None = Query(default=None, max_length=80),
    category: str | None = Query(default=None, max_length=80),
    kind: Literal["dataset", "combined"] | None = None,
    level: str | None = Query(default=None, max_length=40),
    availability: Literal["available", "unavailable"] | None = None,
    validation: Literal["valid", "invalid", "not_checked"] | None = None,
    institution_status: Literal[
        "not_imported", "queued", "processing", "imported", "failed", "partial"
    ]
    | None = Query(default=None, alias="institutionStatus"),
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    settings = request.app.state.settings
    everything = await catalog.alist_all(settings)
    by_key = {e.key: e for e in everything}
    entries = [e for e in everything if e.domain == domain]
    # every entry (not just this domain's) so a combined dataset can name and count its components
    state_known, states = await setup_service.institution_states(ctx, everything)
    shown = [
        e
        for e in entries
        if (not q or _matches(e, q))
        and (not subject or (e.subject or "").casefold() == subject.casefold())
        and (not level or (e.level or "").casefold() == level.casefold())
        and (not category or (e.category or "").casefold() == category.casefold())
        and (kind is None or e.kind == kind)
        and (availability is None or (availability == "available") == e.import_ready)
        and (validation is None or e.validation == validation)
        and (
            institution_status is None
            or (states.get(e.key) or {"status": "not_imported"})["status"] == institution_status
        )
    ]
    shown.sort(key=lambda e: (e.title.casefold(), e.key))
    return ok(
        [_entry_dict(e, states if state_known else None, detail=False, by_key=by_key) for e in shown],
        {
            "total": len(shown),
            "catalogTotal": len(entries),
            "importReady": sum(1 for e in entries if e.import_ready),
            "unavailable": sum(1 for e in entries if not e.import_ready),
            "subjects": sorted({e.subject for e in entries if e.subject}, key=str.casefold),
            "levels": sorted({e.level for e in entries if e.level}, key=str.casefold),
            "categories": sorted({e.category for e in entries if e.category}, key=str.casefold),
            "kinds": sorted({e.kind for e in entries}),
            "combined": sum(1 for e in entries if e.kind == "combined"),
            "institutionStateAvailable": state_known,
            "domain": domain,
            "message": (
                None
                if domain == catalog.COURSES or entries
                else "No coding datasets exist yet. Coding content import is not available."
            ),
        },
    )


@router.get(
    "/dataset-catalog/{key}",
    response_model=Envelope[CatalogDetailOut],
    summary="One catalogue entry: package version, checksum, validation, outline and your state",
)
async def get_catalog_entry(
    key: str,
    request: Request,
    ctx: AuthContext = Depends(require_permission(P.COURSE_CREATE)),
) -> dict[str, Any]:
    everything = await catalog.alist_all(request.app.state.settings)
    by_key = {e.key: e for e in everything}
    entry = by_key.get(key)
    if entry is None:
        raise NotFoundError("Dataset not found in the catalogue")
    # every entry is passed so a combined dataset can report the state of each component
    state_known, states = await setup_service.institution_states(ctx, everything)
    return ok(_entry_dict(entry, states if state_known else None, detail=True, by_key=by_key))

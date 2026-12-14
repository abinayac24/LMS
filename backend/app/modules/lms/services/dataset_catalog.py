"""Central catalogue of the platform-managed datasets (read-only, shared by every institution).

One directory per dataset under ``settings.default_dataset_dir``::

    <key>/catalog.json                 optional registry metadata (see below)
    <key>/dist/<name>.zip              the package (never modified here)
    <key>/dist/<name>.zip.sha256       "<hex digest>  <file name>" (``sha256sum`` format)
    <key>/package/manifest.json        optional, legacy source of the display title / course code

The catalogue belongs to the PLATFORM, not to a tenant: nothing here touches the database, so every
institution sees the same entries, and a college that is created later sees them too. Each entry
reports whether it can be imported (``import_ready``). It can be only when ALL of these hold:

* exactly one package is current (one ZIP in ``dist/``, or ``catalog.json`` names the current one);
* its digest sidecar is well formed AND equals the SHA-256 computed from the file;
* the package passes the SAME structure/manifest validation the import pipeline runs first
  (``inspect_archive`` + ``parse_manifest`` + ``check_manifest``; nothing is extracted).

Anything else is still listed, with the reasons (``problems``), but is never import-ready. Content
checks that need the file bytes (magic bytes of each resource) still run at import time.

Folder layout (all supported at once; a key is unique across it, the legacy folder wins)::

    <base>/courses/<key>/...   course datasets (native, importable)
    <base>/coding/<key>/...    coding datasets (listed for information; no importer yet)
    <base>/<key>/...           LEGACY flat layout, still read as courses (e.g. python-fundamentals)

See ``datasets/PACKAGE_STANDARD.md`` for the package standard.

``catalog.json`` (optional, every field optional; unknown fields are ignored)::

    {"title": "...", "courseCode": "...", "description": "...", "subject": "Programming",
     "level": "Beginner", "version": "1.0", "tags": ["python"], "package": "<zip name>"}

``version`` defaults to the ``-vX.Y`` in the ZIP name. Older packages may stay in ``dist/``: the
current one is the single ZIP, or the one ``package`` names; the others are listed as versions.
Expensive work (hashing + validating one package) is cached per (path, size, mtime), so a changed
file is re-checked automatically. Folder scans and reads run in threads.

Provider-neutral extensions of ``catalog.json`` (all optional; see ``dataset_providers`` and
``dataset_selection``)::

    "category": "Programming"         grouping used by the catalogue filter (defaults to ``subject``)
    "domain": "courses" | "coding"    the content domain (default ``courses``)
    "provider": "native_course"       the source (default ``native_course``)
    "dependencies": ["other-key"]     datasets that must be imported with this one (installed first)
    "kind": "combined",
    "components": [{"key": "a", "version": "1.0"}, {"key": "b"}]
                                      a COMBINED dataset: no package of its own, it references other
                                      catalogue datasets (flat; a component may not itself be
                                      combined). A declared version must equal the component's
                                      current version.

Relations are checked across the whole catalogue (``_resolve_relations``): a missing, unavailable or
circular reference makes the entry unavailable with a reason, never a crash. Every entry is
import-ready only when it AND everything it references are.
"""

import asyncio
import dataclasses
import hashlib
import json
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.errors import BusinessRuleError
from app.core.storage import LocalDiskStorage
from app.modules.lms.filetypes import file_type_for
from app.modules.lms.import_format import (
    MANIFEST_NAME,
    Manifest,
    all_lessons,
    check_manifest,
    parse_manifest,
)
from app.modules.lms.services import dataset_governance as governance
from app.modules.lms.services import dataset_providers as providers
from app.modules.lms.services import dataset_trust as trust_store
from app.modules.lms.services.zip_reader import (
    EntryRejected,
    Issue,
    ZipLimits,
    ZipRejected,
    inspect_archive,
    read_entry_bytes,
)

COURSES = "courses"
CODING = "coding"
DOMAINS = (COURSES, CODING)
ORGANISING_FOLDERS = frozenset(DOMAINS)  # <base>/courses/ and <base>/coding/ hold datasets

_KEY = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_VERSION_IN_NAME = re.compile(r"-v(\d+(?:\.\d+){0,3})\.zip$", re.IGNORECASE)
MAX_BYTES = 1024 * 1024 * 1024
MAX_META_BYTES = 64 * 1024
MAX_ISSUES_SHOWN = 10
_CACHE_LIMIT = 256

# Why an entry is not import-ready (stable codes; the API adds these messages).
PROBLEM_MESSAGES = {
    "PACKAGE_MISSING": "No package file (ZIP) is present in the dataset folder.",
    "PACKAGE_AMBIGUOUS": "Several package files are present and none is named as current.",
    "PACKAGE_SIZE_INVALID": "The package file is empty or larger than the allowed size.",
    "PACKAGE_UNREADABLE": "The package file could not be read.",
    "CHECKSUM_MISSING": "The SHA-256 checksum file is missing.",
    "CHECKSUM_INVALID": "The SHA-256 checksum file is not in a valid format.",
    "CHECKSUM_MISMATCH": "The package does not match its recorded SHA-256 checksum.",
    "PACKAGE_INVALID": "The package failed structure and manifest validation.",
    "PROVIDER_UNAVAILABLE": (
        "The provider of this dataset is not registered on this platform. It is listed for "
        "information only; ask the platform administrator to enable the provider."
    ),
    "PROVIDER_IMPORT_UNSUPPORTED": (
        "The platform cannot import datasets of this provider yet (no importer exists). It is "
        "listed for information only and cannot be selected."
    ),
    "COMBINED_EMPTY": "This combined dataset lists no components.",
    "COMPONENT_MISSING": "A component is not in the catalogue.",
    "COMPONENT_UNAVAILABLE": "A component cannot be imported.",
    "COMPONENT_NOT_PLAIN": "A component is itself a combined dataset (not supported).",
    "COMPONENT_DUPLICATE": "A component is listed more than once.",
    "COMPONENT_VERSION_MISMATCH": "A component's current version differs from the declared one.",
    "DEPENDENCY_MISSING": "A required dataset is not in the catalogue.",
    "DEPENDENCY_UNAVAILABLE": "A required dataset cannot be imported.",
    "DEPENDENCY_CYCLE": "The dataset's dependencies form a cycle.",
    # governance of externally sourced packages (services/dataset_governance.py); native packages never get these
    "GOVERNANCE_REVIEW_MISSING": (
        "This package comes from an external source and has no review record, so it cannot be imported "
        "until rights, malware scan, privacy and unsupported content have been reviewed and approved."
    ),
    "GOVERNANCE_REVIEW_INVALID": "The review record for this package is malformed, inconsistent or was changed after it was sealed.",
    "GOVERNANCE_REVIEW_STALE": "The package changed after it was reviewed. The earlier review no longer applies; it must be approved again.",
    "GOVERNANCE_RIGHTS": "Source and rights are not approved: the rights holder, licence and a written permission reference are required.",
    "GOVERNANCE_MALWARE": "There is no clean malware scan from an approved scanner for this exact package.",
    "GOVERNANCE_PRIVACY": "The privacy review is not complete: flagged possible personal data still needs a reviewer decision.",
    "GOVERNANCE_UNSUPPORTED": "Some content was not converted and still needs a reviewer decision (accepted, remediation required or rejected).",
    "GOVERNANCE_COMPLETENESS": "The conversion is incomplete and a reviewer has not acknowledged that.",
    "GOVERNANCE_NOT_APPROVED": "The package review has not been approved.",
    "GOVERNANCE_SCAN": "The server has no clean malware scan on record for this exact package (it is missing, failed, inconclusive, infected or the scanner is unavailable).",
    "GOVERNANCE_APPROVAL": "No authorised reviewer has approved this exact package and review record (an approval is missing, outdated or was rejected).",
    "GOVERNANCE_REVOKED": "The approval of this package was revoked by an authorised reviewer. It cannot be imported until it is reviewed and approved again.",
    "GOVERNANCE_UNCLASSIFIED": "This package is not registered with the platform as native or externally sourced, and strict classification is on.",
    "GOVERNANCE_TRUST_UNAVAILABLE": "The governance authority store could not be read, so no package is offered for import right now.",
}

NATIVE = providers.NATIVE
COMBINED = "combined"
_PROVIDER_NAME = re.compile(r"^[a-z][a-z0-9_]{0,39}$")

_CONTENT_LABELS = {
    "markdown": "Markdown lessons",
    "document": "Documents (PDF, Office)",
    "image": "Images",
    "video": "Videos",
    "text": "Text and data files",
    "link": "External links",
}


@dataclass(frozen=True)
class DefaultDataset:
    """What the import workflow needs: a verified, import-ready package."""

    key: str
    domain: str
    title: str
    course_code: str | None
    filename: str
    path: Path
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class CatalogEntry:
    key: str
    domain: str
    title: str
    course_code: str | None
    description: str | None = None
    summary: str | None = None
    subject: str | None = None
    level: str | None = None
    tags: tuple[str, ...] = ()
    version: str | None = None
    filename: str | None = None
    path: Path | None = None
    size_bytes: int | None = None
    sha256: str | None = None  # computed from the file when it could be read
    checksum: str = "not_checked"  # verified | mismatch | missing | invalid | not_checked
    validation: str = "not_checked"  # valid | invalid | not_checked
    issues: tuple[dict[str, str | None], ...] = ()
    problems: tuple[str, ...] = ()
    format_version: str | None = None
    generator: str | None = None
    exported_at: str | None = None
    duration: str | None = None
    counts: dict[str, int] | None = None
    content_types: tuple[dict[str, Any], ...] = ()
    objectives: tuple[str, ...] = ()
    outline: tuple[dict[str, Any], ...] = ()
    versions: tuple[dict[str, Any], ...] = ()
    # provider-neutral description (see ``dataset_providers`` / ``dataset_selection``)
    category: str | None = None
    provider: str = NATIVE
    kind: str = "dataset"  # "dataset" (one package) | "combined" (references other datasets)
    components: tuple[dict[str, Any], ...] = ()  # combined only: {"key", "version"|None}
    dependencies: tuple[str, ...] = ()
    domains: tuple[str, ...] = ()  # every domain this entry touches (a combined one may span several)
    # governance of externally sourced packages (``dataset_governance``); None = native, not required
    source: dict[str, str] | None = None  # from catalog.json (display hint; the review record is authoritative)
    governance: dict[str, Any] | None = None

    @property
    def import_ready(self) -> bool:
        if self.problems:
            return False
        if self.kind == COMBINED:
            return bool(self.components)
        return self.path is not None and self.sha256 is not None

    @property
    def capabilities(self) -> tuple[str, ...]:
        info = providers.info(self.provider)
        if info is None:
            return ()
        return info.capabilities if self.import_ready else ()

    def as_default(self) -> DefaultDataset | None:
        if not self.import_ready or self.path is None or self.sha256 is None:
            return None
        return DefaultDataset(
            self.key,
            self.domain,
            self.title,
            self.course_code,
            self.path.name,
            self.path,
            self.sha256,
            int(self.size_bytes or 0),
        )


# ----------------------------------------------------------------------------- package checks
@dataclass(frozen=True)
class _Checked:
    sha256: str | None
    issues: tuple[Issue, ...]
    manifest: Manifest | None
    summary: dict[str, Any] | None
    content_types: tuple[dict[str, Any], ...]
    unreadable: bool = False


_CACHE: dict[tuple[str, int, str], _Checked] = {}  # (SHA-256 of the file bytes, size): content-addressed


def _digest_file(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _content_types(manifest: Manifest, paths: list[str]) -> tuple[dict[str, Any], ...]:
    """What the package contains, by kind: lesson text, file categories, external links."""
    counts: dict[str, int] = {}

    def bump(kind: str) -> None:
        counts[kind] = counts.get(kind, 0) + 1

    for _, lesson in all_lessons(manifest):
        if lesson.body_file or lesson.body_markdown:
            bump("markdown")
        for resource in lesson.resources:
            if resource.kind == "link":
                bump("link")
    for path in paths:
        if path == MANIFEST_NAME or path.lower().endswith(".md"):
            continue
        try:
            category = file_type_for(path.rsplit(".", 1)[-1].lower()).category
        except ValueError:
            continue
        bump({"document": "document", "image": "image", "video": "video"}.get(category, "text"))
    return tuple(
        {"key": k, "label": _CONTENT_LABELS[k], "count": n}
        for k, n in sorted(counts.items(), key=lambda kv: list(_CONTENT_LABELS).index(kv[0]))
    )


async def _check_package(
    path: Path, size: int, limits: ZipLimits, digest: str | None = None
) -> _Checked:
    """Run the import pipeline's structure/manifest validation on the file (hashing it unless ``digest``,
    its SHA-256, is already known)."""
    if digest is None:
        try:
            digest = await asyncio.to_thread(_digest_file, path)
        except OSError:
            return _Checked(None, (), None, None, (), unreadable=True)
    storage = LocalDiskStorage(path.parent)  # read-only use: no key is ever written
    try:
        inspection = await inspect_archive(storage, path.name, size, limits)
        files = {e.path.casefold(): e for e in inspection.files}
        issues = list(inspection.issues)
        entry = files.get(MANIFEST_NAME)
        if entry is None or entry.path != MANIFEST_NAME:
            issues.append(
                Issue("MANIFEST_MISSING", f"The package must contain {MANIFEST_NAME} at its root.")
            )
            return _Checked(digest, tuple(issues), None, None, ())
        raw = await read_entry_bytes(
            storage, path.name, inspection, entry, limits, max_bytes=limits.max_manifest_bytes
        )
        manifest, manifest_issues = parse_manifest(raw)
        if manifest is None:
            return _Checked(digest, tuple(issues + manifest_issues), None, None, ())
        cross, summary = check_manifest(manifest, files, limits)
        issues += cross
        return _Checked(
            digest,
            tuple(issues),
            manifest,
            summary,
            _content_types(manifest, [e.path for e in inspection.files]),
        )
    except (ZipRejected, EntryRejected) as exc:
        return _Checked(digest, (Issue(exc.code, exc.message),), None, None, ())
    except (OSError, ValueError):
        return _Checked(
            digest,
            (Issue("PACKAGE_UNREADABLE", "The package could not be read."),),
            None,
            None,
            (),
            unreadable=True,
        )


async def _checked(path: Path, size: int, limits: ZipLimits) -> _Checked:
    """Hash the file's CURRENT bytes on every call and cache the (expensive) validation by that digest.

    The cache key is the content hash, not path/size/mtime: replacing a package with different bytes of
    the same size and modification time can therefore never serve a stale verdict."""
    try:
        digest = await asyncio.to_thread(_digest_file, path)
    except OSError:
        return _Checked(None, (), None, None, (), unreadable=True)
    key = (digest, size, repr(limits))  # the verdict also depends on the limits it was computed under
    found = _CACHE.get(key)
    if found is None:
        found = await _check_package(path, size, limits, digest)
        if not found.unreadable:
            if len(_CACHE) >= _CACHE_LIMIT:
                _CACHE.clear()
            _CACHE[key] = found
    return found


# ----------------------------------------------------------------------------- folder scan
@dataclass
class _Raw:
    root: Path
    meta: dict[str, Any] = field(default_factory=dict)
    legacy_title: str | None = None
    legacy_code: str | None = None
    zips: list[Path] = field(default_factory=list)
    folder_domain: str = COURSES  # from the organising folder (``courses/`` or ``coding/``)


def _str(value: Any, limit: int) -> str | None:
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


def _read_meta(root: Path) -> dict[str, Any]:
    """``catalog.json``: validated field by field; anything odd is simply ignored."""
    try:
        path = root / "catalog.json"
        if path.stat().st_size > MAX_META_BYTES:
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    tags = data.get("tags")
    provider = _str(data.get("provider"), 40)
    domain = _str(data.get("domain"), 16)
    kind = _str(data.get("kind"), 16)
    raw_components = data.get("components")
    components: list[dict[str, Any]] = []
    if isinstance(raw_components, list):
        for c in raw_components[:50]:
            ckey = _str(c.get("key"), 64) if isinstance(c, dict) else None
            if ckey and _KEY.match(ckey):
                components.append({"key": ckey, "version": _str(c.get("version"), 32)})
    raw_deps = data.get("dependencies")
    deps = (
        tuple(d for d in dict.fromkeys(raw_deps[:20]) if isinstance(d, str) and _KEY.match(d))
        if isinstance(raw_deps, list)
        else ()
    )
    raw_source = data.get("source")
    source: dict[str, str] | None = None
    if isinstance(raw_source, dict):
        stype, sref = _str(raw_source.get("type"), 40), _str(raw_source.get("reference"), 200)
        # a declared source only ever ADDS governance; a malformed one still marks the package external
        source = {"type": stype or "unspecified", "reference": sref or ""}
    return {
        "source": source,
        "category": _str(data.get("category"), 80),
        "provider": provider if provider and _PROVIDER_NAME.match(provider) else None,
        "domain": domain if domain in DOMAINS else None,
        "kind": COMBINED if kind == COMBINED else None,
        "components": tuple(components),
        "dependencies": deps,
        "title": _str(data.get("title"), 200),
        "course_code": _str(data.get("courseCode"), 64),
        "description": _str(data.get("description"), 2000),
        "subject": _str(data.get("subject"), 80),
        "level": _str(data.get("level"), 40),
        "version": _str(data.get("version"), 32),
        "package": _str(data.get("package"), 200),
        "tags": tuple(t.strip()[:40] for t in tags[:12] if isinstance(t, str) and t.strip())
        if isinstance(tags, list)
        else (),
    }


def _legacy_title(root: Path) -> tuple[str | None, str | None]:
    try:
        data = json.loads((root / "package" / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    course = data.get("course") if isinstance(data, dict) else None
    if not isinstance(course, dict):
        return None, None
    return _str(course.get("title"), 200), _str(course.get("code"), 64)


def _dataset_roots(base: Path) -> list[tuple[Path, str]]:
    """(folder, domain) of every candidate dataset folder: the organised layout
    ``<base>/courses/<key>`` and ``<base>/coding/<key>`` plus the legacy flat ``<base>/<key>``
    (courses). A key is unique across the layout: the legacy folder wins, then ``courses``."""
    found: list[tuple[Path, str]] = []
    seen: set[str] = set()
    layout = ((base, COURSES), (base / COURSES, COURSES), (base / CODING, CODING))
    for parent, domain in layout:
        try:
            children = sorted(p for p in parent.iterdir() if p.is_dir() and _KEY.match(p.name))
        except OSError:
            continue
        for child in children:
            if parent == base and child.name in ORGANISING_FOLDERS:
                continue  # an organising folder, not a dataset
            if child.name in seen:
                continue
            seen.add(child.name)
            found.append((child, domain))
    return found


def _scan(base: Path) -> list[_Raw]:
    out: list[_Raw] = []
    for root, folder_domain in _dataset_roots(base):
        dist = root / "dist"
        if not dist.is_dir() and not (root / "catalog.json").is_file():
            continue  # not a dataset folder (build output, notes ...)
        legacy_title, legacy_code = _legacy_title(root)
        try:
            zips = sorted(p for p in dist.glob("*.zip") if p.is_file())
        except OSError:
            zips = []
        out.append(_Raw(root, _read_meta(root), legacy_title, legacy_code, zips, folder_domain))
    return out


def _version_of(zip_name: str) -> str | None:
    found = _VERSION_IN_NAME.search(zip_name)
    return found.group(1) if found else None


def _sidecar(path: Path) -> tuple[str | None, str | None]:
    """(digest, problem code) from ``<zip>.sha256``."""
    sidecar = path.with_name(path.name + ".sha256")
    try:
        text = sidecar.read_text(encoding="ascii")
    except FileNotFoundError:
        return None, "CHECKSUM_MISSING"
    except (OSError, UnicodeDecodeError):
        return None, "CHECKSUM_INVALID"
    parts = text.split()
    digest = parts[0].lower() if parts else ""
    return (digest, None) if _DIGEST.match(digest) else (None, "CHECKSUM_INVALID")


def _versions(raw: _Raw, current: Path | None) -> tuple[dict[str, Any], ...]:
    out = []
    for zip_path in raw.zips:
        digest, _ = _sidecar(zip_path)
        try:
            size = zip_path.stat().st_size
        except OSError:
            size = None
        out.append(
            {
                "version": _version_of(zip_path.name),
                "filename": zip_path.name,
                "current": zip_path == current,
                "sizeBytes": size,
                "sha256": digest,
            }
        )
    return tuple(out)


async def _entry(
    raw: _Raw, limits: ZipLimits, trust: trust_store.Trust | None = None
) -> CatalogEntry:
    meta = raw.meta
    key = raw.root.name
    fallback_title = key.replace("-", " ").title()
    problems: list[str] = []

    provider = meta.get("provider") or NATIVE
    kind = meta.get("kind") or "dataset"
    folder_domain = meta.get("domain") or raw.folder_domain
    if kind == COMBINED or provider != NATIVE or folder_domain != COURSES:
        # No package of its own: a combined dataset only references others, and an entry of another
        # provider is described, not hosted, here. Relations are checked in ``_resolve_relations``.
        domain = folder_domain
        if kind == COMBINED and not meta.get("components"):
            problems.append("COMBINED_EMPTY")
        if providers.get(provider) is None:
            problems.append("PROVIDER_UNAVAILABLE")
        elif kind != COMBINED:
            reason = providers.import_problem(provider, domain)
            if reason:
                problems.append(reason)
        return CatalogEntry(
            key=key,
            domain=domain,
            title=meta.get("title") or fallback_title,
            course_code=meta.get("course_code"),
            description=meta.get("description"),
            subject=meta.get("subject"),
            level=meta.get("level"),
            tags=meta.get("tags") or (),
            version=meta.get("version"),
            problems=tuple(problems),
            category=meta.get("category") or meta.get("subject"),
            provider=provider,
            kind=kind,
            components=meta.get("components") or (),
            dependencies=meta.get("dependencies") or (),
            domains=(domain,),
        )

    current: Path | None = None
    if len(raw.zips) == 1:
        current = raw.zips[0]
    elif not raw.zips:
        problems.append("PACKAGE_MISSING")
    else:
        named = meta.get("package")
        current = next((z for z in raw.zips if z.name == named), None)
        if current is None:
            problems.append("PACKAGE_AMBIGUOUS")

    base: dict[str, Any] = {
        "key": key,
        "domain": COURSES,
        "title": meta.get("title") or raw.legacy_title or fallback_title,
        "course_code": meta.get("course_code") or raw.legacy_code,
        "description": meta.get("description"),
        "subject": meta.get("subject"),
        "level": meta.get("level"),
        "tags": meta.get("tags") or (),
        "versions": await asyncio.to_thread(_versions, raw, current),
        "category": meta.get("category") or meta.get("subject"),
        "dependencies": meta.get("dependencies") or (),
        "domains": (COURSES,),
    }
    if current is None:
        return CatalogEntry(**base, version=meta.get("version"), problems=tuple(problems))

    base["filename"] = current.name
    base["path"] = current
    base["version"] = meta.get("version") or _version_of(current.name)
    try:
        size = (await asyncio.to_thread(current.stat)).st_size
    except OSError:
        return CatalogEntry(**base, problems=tuple(problems + ["PACKAGE_UNREADABLE"]))
    base["size_bytes"] = size
    if size <= 0 or size > MAX_BYTES:
        return CatalogEntry(**base, problems=tuple(problems + ["PACKAGE_SIZE_INVALID"]))

    recorded, side_problem = await asyncio.to_thread(_sidecar, current)
    if side_problem:
        problems.append(side_problem)
    checked = await _checked(current, size, limits)
    if checked.unreadable or checked.sha256 is None:
        return CatalogEntry(**base, problems=tuple(problems + ["PACKAGE_UNREADABLE"]))
    base["sha256"] = checked.sha256
    checksum = "verified" if recorded == checked.sha256 else "mismatch"
    if side_problem == "CHECKSUM_MISSING":
        checksum = "missing"
    elif side_problem:
        checksum = "invalid"
    elif checksum == "mismatch":
        problems.append("CHECKSUM_MISMATCH")

    manifest = checked.manifest
    if manifest is not None:
        course = manifest.course
        base["title"] = meta.get("title") or raw.legacy_title or course.title
        base["course_code"] = meta.get("course_code") or raw.legacy_code or course.code
        base["description"] = meta.get("description") or course.description
        base["summary"] = course.summary
        base["duration"] = course.duration
        base["objectives"] = tuple(course.learning_objectives)
        base["format_version"] = manifest.format_version
        package = manifest.package
        if package is not None:
            base["generator"] = package.generator
            base["exported_at"] = package.exported_at.isoformat() if package.exported_at else None
        base["outline"] = tuple(
            {
                "title": m.title,
                "sections": len(m.sections),
                "lessons": len(m.lessons) + sum(len(s.lessons) for s in m.sections),
            }
            for m in course.modules
        )
    issues = tuple(
        {"code": i.code, "message": i.message, "path": i.path}
        for i in checked.issues[:MAX_ISSUES_SHOWN]
    )
    if checked.issues:
        problems.append("PACKAGE_INVALID")
    # governance: native packages are exempt; anything external fails closed (server-side, here, so every
    # selection, import, retry and update-copy path that checks import_ready is covered)
    review_present, review = await asyncio.to_thread(governance.read_review, raw.root)
    gov = governance.evaluate(
        package_sha256=checked.sha256,
        extensions=manifest.extensions if manifest is not None else None,
        review_present=review_present,
        review=review,
        declared_source=meta.get("source"),
        authority=(trust or trust_store.UNAVAILABLE).authority_for(key, checked.sha256),
    )
    if gov.required:
        problems.extend(c for c in gov.problem_codes() if c not in problems)
        base["source"] = (
            meta.get("source")
            or gov.summary.get("registeredSource")
            or (gov.summary.get("source") if isinstance(gov.summary.get("source"), dict) else None)
        )
        base["governance"] = gov.as_dict()
    return CatalogEntry(
        **base,
        checksum=checksum,
        validation="invalid" if checked.issues else "valid",
        issues=issues,
        problems=tuple(problems),
        counts=checked.summary["counts"] if checked.summary else None,
        content_types=checked.content_types,
    )


# ----------------------------------------------------------------------------- public API
class NativeCourseProvider:
    """LMS course packages (and the folder registry) of the platform dataset directory. Imports run
    through the built-in validate -> import worker pipeline."""

    name = NATIVE
    label = "LMS course packages"
    domains: tuple[str, ...] = (COURSES,)
    capabilities = frozenset(
        {providers.CAP_IMPORT, providers.CAP_RETRY, providers.CAP_VERSION_COPY}
    )
    native_pipeline = True

    async def list_entries(self, settings: Settings) -> list[CatalogEntry]:
        raws = await asyncio.to_thread(_scan, Path(settings.default_dataset_dir))
        limits = ZipLimits.from_settings(settings)
        trust = await trust_store.load(settings)  # read per build: a revocation applies at once
        return list(await asyncio.gather(*(_entry(r, limits, trust) for r in raws)))


providers.register(NativeCourseProvider())


def _resolve_relations(entries: list[CatalogEntry]) -> list[CatalogEntry]:
    """Check ``components`` and ``dependencies`` across the whole catalogue.

    An entry is only import-ready when it and everything it references are. A missing, unavailable
    or circular reference becomes a problem code on the referencing entry (never an exception), and
    a combined entry's domain follows its components."""
    by_key = {e.key: e for e in entries}
    intrinsic_ok = {e.key: not e.problems for e in entries}
    extra: dict[str, list[str]] = {e.key: [] for e in entries}

    def add(key: str, code: str) -> None:
        if code not in extra[key]:
            extra[key].append(code)

    def refs(e: CatalogEntry) -> list[str]:
        return [*e.dependencies, *[c["key"] for c in e.components]]

    # cycles: DFS over dependencies + components
    state: dict[str, int] = {}  # 1 = in progress, 2 = done

    def visit(key: str, stack: list[str]) -> None:
        if state.get(key) == 2:
            return
        state[key] = 1
        stack.append(key)
        for ref in refs(by_key[key]):
            if ref not in by_key:
                continue
            if state.get(ref) == 1:
                for member in stack[stack.index(ref) :]:
                    add(member, "DEPENDENCY_CYCLE")
            else:
                visit(ref, stack)
        stack.pop()
        state[key] = 2

    for e in entries:
        visit(e.key, [])

    for e in entries:
        for dep in e.dependencies:
            if dep not in by_key or dep == e.key:
                add(e.key, "DEPENDENCY_MISSING")
        seen: set[str] = set()
        for comp in e.components:
            ckey = comp["key"]
            if ckey in seen:
                add(e.key, "COMPONENT_DUPLICATE")
            seen.add(ckey)
            target = by_key.get(ckey)
            if target is None or ckey == e.key:
                add(e.key, "COMPONENT_MISSING")
            elif target.kind == COMBINED:
                add(e.key, "COMPONENT_NOT_PLAIN")
            elif comp.get("version") and target.version and comp["version"] != target.version:
                add(e.key, "COMPONENT_VERSION_MISMATCH")

    # availability propagates through references until it settles (cycles are already flagged)
    ok = {k: intrinsic_ok[k] and not extra[k] for k in by_key}
    changed = True
    while changed:
        changed = False
        for e in entries:
            for dep in e.dependencies:
                if dep in by_key and not ok[dep] and ok[e.key]:
                    add(e.key, "DEPENDENCY_UNAVAILABLE")
                    ok[e.key] = False
                    changed = True
            for comp in e.components:
                tgt = comp["key"]
                if tgt in by_key and not ok[tgt] and ok[e.key]:
                    add(e.key, "COMPONENT_UNAVAILABLE")
                    ok[e.key] = False
                    changed = True

    out: list[CatalogEntry] = []
    for e in entries:
        changes: dict[str, Any] = {}
        if extra[e.key]:
            changes["problems"] = (*e.problems, *extra[e.key])
        if e.kind == COMBINED and e.components:
            comp_domains = tuple(
                dict.fromkeys(by_key[c["key"]].domain for c in e.components if c["key"] in by_key)
            )
            if comp_domains:
                changes["domains"] = comp_domains
                changes["domain"] = comp_domains[0] if len(comp_domains) == 1 else e.domain
        out.append(dataclasses.replace(e, **changes) if changes else e)
    return out


async def alist_all(settings: Settings) -> list[CatalogEntry]:
    """Every catalogue entry of every provider and domain, relations resolved."""
    batches = await asyncio.gather(*(p.list_entries(settings) for p in providers.all_providers()))
    entries = [e for batch in batches for e in batch]
    return _resolve_relations(entries)


async def alist_catalog(settings: Settings, domain: str = COURSES) -> list[CatalogEntry]:
    """Every dataset of one domain, import-ready or not (see ``CatalogEntry.problems``)."""
    return [e for e in await alist_all(settings) if e.domain == domain]


async def aget_entry(settings: Settings, key: str) -> CatalogEntry | None:
    if not _KEY.match(key):
        return None
    return next((e for e in await alist_all(settings) if e.key == key), None)


async def alist_default_datasets(settings: Settings, domain: str = COURSES) -> list[DefaultDataset]:
    """Only the datasets an institution may import now (verified checksum + valid package)."""
    return [d for e in await alist_catalog(settings, domain) if (d := e.as_default())]


_UNAVAILABLE = "The default dataset is not available on the server."


async def iter_file(dataset: DefaultDataset, chunk_size: int = 1024 * 1024) -> AsyncIterator[bytes]:
    """Stream the package in chunks (never the whole file in memory); every read runs in a thread.

    The digest is NOT checked here: the caller compares the SHA-256 that storage computes while
    writing these same bytes with ``dataset.sha256`` (one pass, so the file cannot change between
    a check and the copy)."""
    try:
        handle = await asyncio.to_thread(dataset.path.open, "rb")
    except OSError as exc:
        raise BusinessRuleError(_UNAVAILABLE, code="DEFAULT_DATASET_UNAVAILABLE") from exc
    try:
        while True:
            block = await asyncio.to_thread(handle.read, chunk_size)
            if not block:
                break
            yield block
    except OSError as exc:
        raise BusinessRuleError(_UNAVAILABLE, code="DEFAULT_DATASET_UNAVAILABLE") from exc
    finally:
        await asyncio.to_thread(handle.close)


async def amanifest_structure(
    settings: Settings, entry: CatalogEntry
) -> dict[str, dict[str, str]] | None:
    """``{"modules"|"sections"|"lessons": {manifest key: title}}`` of the entry's current package,
    from the same cached, validated read the catalogue already did (None when it is not readable).
    Read-only; used to compare a newer version with what an institution imported."""
    if entry.path is None or entry.size_bytes is None:
        return None
    checked = await _checked(entry.path, int(entry.size_bytes), ZipLimits.from_settings(settings))
    manifest = checked.manifest
    if manifest is None:
        return None
    out: dict[str, dict[str, str]] = {"modules": {}, "sections": {}, "lessons": {}}
    for module in manifest.course.modules:
        out["modules"][module.key] = module.title
        for lesson in module.lessons:
            out["lessons"][lesson.key] = lesson.title
        for section in module.sections:
            out["sections"][section.key] = section.title
            for lesson in section.lessons:
                out["lessons"][lesson.key] = lesson.title
    return out

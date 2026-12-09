"""Stage 8: CIM -> package directory (``manifest.json``, ``lessons/**.md``, ``files/**``).

The manifest is the APPROVED format (``agnohire-course-package`` 1.0). The extra metadata the
architecture asks for (source, rights, descriptions, providers, resource types, original filenames,
per-file checksums, content version, structured unsupported content, review state) is NOT written as
new first-class fields, because format 1.1 is still a proposal awaiting Phase 0 approval. It is placed
under the existing optional ``extensions`` object, which the 1.0 importer accepts, ignores and never
stores. No key in it uses a name the importer refuses (owner, permission, user, role, token, ...).

Everything is derived from the input only: no clock, no randomness, no absolute paths.
"""

import hashlib
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import NAME, VERSION
from .cim import CimCourse, CimFile, CimLesson
from .htmlmd import PH_CLOSE, PH_OPEN
from .limits import Limits

FORMAT = "agnohire-course-package"
FORMAT_VERSION = "1.0"
EXTENSION_KEY = "agnohireIngestion"
METADATA_FORMAT = "agnohire-ingestion-metadata"
METADATA_VERSION = "0.1-proposed"  # mirrors docs/UNIVERSAL_CONTENT_INGESTION_ARCHITECTURE.md section 4 (not approved)
_FOLDERS = {"image": "img", "document": "docs", "video": "video", "other": "data"}
_PLACEHOLDER = re.compile(re.escape(PH_OPEN) + r"([0-9a-f]{40}\.[a-z0-9]{1,8})" + re.escape(PH_CLOSE))
_PRIVATE = re.compile("[]")


@dataclass
class EmitOptions:
    package_version: str
    content_version: int
    source: dict[str, Any]  # type, id, reference, sourceVersion, backupDate (ISO or None)


@dataclass
class EmitResult:
    manifest: dict[str, Any]
    manifest_bytes: bytes
    files: list[dict[str, Any]] = field(default_factory=list)  # every file in the package except the manifest
    lesson_keys: dict[str, list[str]] = field(default_factory=dict)  # source ref -> lesson keys
    module_keys: dict[str, str] = field(default_factory=dict)  # source ref -> module key
    content_sha256: str = ""
    counts: dict[str, int] = field(default_factory=dict)


def _conversion_summary(course: CimCourse) -> dict[str, Any]:
    """What the conversion itself says about completeness (the same rule as the report's banner)."""
    statuses = [r.status for r in course.records]
    return {
        "complete": bool(statuses) and all(s == "converted" for s in statuses) and not course.structure_issues,
        "converted": statuses.count("converted"),
        "partial": statuses.count("partial"),
        "unsupported": statuses.count("unsupported"),
        "structureIssues": len(course.structure_issues),
    }


def _privacy_block(course: CimCourse, lesson_keys: dict[str, list[str]]) -> dict[str, Any]:
    """The privacy facts a reviewer must resolve: policy applied and possible identifiers (never their values)."""
    p = course.privacy
    findings = [
        {"id": f["id"], "kind": f["kind"], "inCode": bool(f.get("inCode")), "lessons": sorted(lesson_keys.get(str(f["where"]), []))}
        for f in course.identifier_findings
    ]
    return {
        "policyVersion": p.get("policyVersion"),
        "emailPolicy": p.get("emailPolicy"),
        "emailOptOut": p.get("emailPolicy") == "keep",
        "emailsRedacted": p.get("emailsRedacted", 0),
        "emailsKeptByPolicy": p.get("emailsKeptByPolicy", 0),
        "emailsKeptInCode": p.get("emailsKeptInCode", 0),
        "identifiersFlagged": p.get("identifiersFlagged", 0),
        "identifierFindings": findings,
    }


def _slug(name: str) -> str:
    stem = name.rsplit(".", 1)[0] if "." in name else name
    value = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")[:40].strip("-")
    return value or "file"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def emit(course: CimCourse, package_dir: Path, options: EmitOptions, limits: Limits) -> EmitResult:
    if package_dir.exists() and any(package_dir.iterdir()):
        raise FileExistsError(f"{package_dir} is not empty")
    package_dir.mkdir(parents=True, exist_ok=True)

    # ---- keys and file paths, in document order (deterministic)
    used_files: dict[str, CimFile] = {}
    lesson_keys: dict[str, list[str]] = {}
    module_keys: dict[str, str] = {}
    for mi, module in enumerate(course.modules, start=1):
        module.key = f"m{mi:02d}"
        module_keys[module.source_ref] = module.key
        lesson_no = 0
        for si, section in enumerate(module.sections, start=1):
            section.key = f"{module.key}-s{si:02d}"
            for lesson in section.lessons:
                lesson_no += 1
                lesson.key = f"{module.key}-l{lesson_no:03d}"
                lesson_keys.setdefault(lesson.source_ref, []).append(lesson.key)
                for resource in lesson.resources:
                    if resource.file is not None and resource.file.uid not in used_files:
                        used_files[resource.file.uid] = resource.file
    for index, cf in enumerate(used_files.values(), start=1):
        cf.out_path = f"files/{_FOLDERS[cf.category]}/f{index:03d}-{_slug(cf.original_filename)}.{cf.extension}"

    # ---- files (copied and re-verified)
    files_index: list[dict[str, Any]] = []
    for cf in used_files.values():
        assert cf.out_path is not None
        target = package_dir.joinpath(*cf.out_path.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cf.source_path, target)
        digest = _sha256_file(target)
        if digest != cf.sha256 or target.stat().st_size != cf.size:
            raise RuntimeError(f"copy of {cf.uid} does not match its checksum")
        files_index.append({
            "path": cf.out_path, "sha256": cf.sha256, "size": cf.size, "mediaType": cf.media_type,
            "originalFilename": cf.original_filename, "sourceLicence": cf.source_licence, "source": cf.source_ref,
        })

    # ---- lessons
    lesson_meta: dict[str, Any] = {}
    manifest_modules: list[dict[str, Any]] = []
    body_files: list[dict[str, Any]] = []
    counts = {"modules": 0, "sections": 0, "lessons": 0, "fileResources": 0, "linkResources": 0}
    for module in course.modules:
        counts["modules"] += 1
        sections_out = []
        for section in module.sections:
            counts["sections"] += 1
            lessons_out = []
            for lesson in section.lessons:
                counts["lessons"] += 1
                lessons_out.append(_lesson(lesson, module.key or "", package_dir, lesson_meta, body_files, counts))
            section_entry: dict[str, Any] = {"key": section.key, "title": section.title}
            if section.description:
                section_entry["description"] = section.description[: limits.max_description_chars]
            section_entry["lessons"] = lessons_out
            sections_out.append(section_entry)
        manifest_modules.append({"key": module.key, "title": module.title, "sections": sections_out})

    course_entry: dict[str, Any] = {"code": course.code, "title": course.title}
    if course.description:
        course_entry["description"] = course.description[: limits.max_course_description_chars]
    course_entry["modules"] = manifest_modules
    package_entry: dict[str, Any] = {"title": course.title, "generator": f"{NAME}/{VERSION}"}
    if options.source.get("backupDate"):
        package_entry["exportedAt"] = options.source["backupDate"]
    core = {"format": FORMAT, "formatVersion": FORMAT_VERSION, "package": package_entry, "course": course_entry}

    all_files = sorted(files_index + body_files, key=lambda f: f["path"])
    content_sha256 = hashlib.sha256(
        (json.dumps(core, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
         + "\n".join(f"{f['path']}:{f['sha256']}" for f in all_files)).encode("utf-8")
    ).hexdigest()

    metadata: dict[str, Any] = {
        "metadataFormat": METADATA_FORMAT,
        "metadataVersion": METADATA_VERSION,
        "packageVersion": options.package_version,
        "contentVersion": options.content_version,
        "contentSha256": content_sha256,
        "source": {k: v for k, v in options.source.items() if v is not None},
        "converter": {"name": NAME, "version": VERSION},
        "rights": course.rights.as_dict() if course.rights is not None and course.rights.as_dict() else None,
        "review": {"required": True, "status": "pending"},
        "modules": {m.key: {"source": m.source_ref} for m in course.modules},
        "lessons": lesson_meta,
        "files": sorted(files_index, key=lambda f: f["path"]),
        # stable ids (U001 ...) are what the review record's dispositions refer to
        "unsupported": [{"id": f"U{n:03d}", **u.as_dict()} for n, u in enumerate(course.unsupported, 1)],
        "conversion": _conversion_summary(course),
        "privacy": _privacy_block(course, lesson_keys),
    }
    manifest = dict(core)
    manifest["extensions"] = {EXTENSION_KEY: metadata}
    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    (package_dir / "manifest.json").write_bytes(manifest_bytes)
    return EmitResult(manifest, manifest_bytes, all_files, lesson_keys, module_keys, content_sha256, counts)


def _lesson(lesson: CimLesson, module_key: str, package_dir: Path, lesson_meta: dict[str, Any],
            body_files: list[dict[str, Any]], counts: dict[str, int]) -> dict[str, Any]:
    entry: dict[str, Any] = {"key": lesson.key, "title": lesson.title, "type": lesson.type}

    def swap(match: re.Match[str]) -> str:
        uid = match.group(1)
        found = next((r.file for r in lesson.resources if r.file is not None and r.file.uid == uid), None)
        if found is None or found.out_path is None:
            raise RuntimeError(f"lesson {lesson.key} references an undeclared image")
        return "../../" + found.out_path

    body = _PRIVATE.sub("", _PLACEHOLDER.sub(swap, lesson.body)).strip()
    if body:
        assert lesson.key is not None
        rel = f"lessons/{module_key}/{lesson.key.split('-', 1)[1]}.md"
        data = (body + "\n").encode("utf-8")
        target = package_dir.joinpath(*rel.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        body_files.append({"path": rel, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)})
        entry["bodyFile"] = rel
    resources_out = []
    resources_meta = []
    for index, resource in enumerate(lesson.resources):
        if resource.kind == "file":
            assert resource.file is not None and resource.file.out_path is not None
            resources_out.append({"kind": "file", "path": resource.file.out_path, "title": resource.title,
                                  "primary": resource.primary, "downloadable": resource.downloadable})
            counts["fileResources"] += 1
        else:
            resources_out.append({"kind": "link", "url": resource.url, "title": resource.title, "primary": resource.primary})
            counts["linkResources"] += 1
        meta: dict[str, Any] = {"index": index, "resourceType": resource.resource_type}
        if resource.provider:
            meta["provider"] = resource.provider
        if resource.file is not None:
            meta["originalFilename"] = resource.file.original_filename
        if resource.source_ref:
            meta["source"] = resource.source_ref
        resources_meta.append(meta)
    if resources_out:
        entry["resources"] = resources_out
    lesson_entry_meta: dict[str, Any] = {"source": lesson.source_ref, "sourceType": lesson.source_type}
    if lesson.description:
        lesson_entry_meta["description"] = lesson.description
    if resources_meta:
        lesson_entry_meta["resources"] = resources_meta
    lesson_meta[lesson.key or ""] = lesson_entry_meta
    return entry

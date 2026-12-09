"""AgnoHire course package format, version 1.x (``manifest.json``).

A package is a ZIP whose root holds ``manifest.json`` plus the files the manifest references.
This module defines the manifest schema, its validation and its cross-checks against the archive.
The human-readable specification with examples is in ``docs/CONTENT_IMPORT_EXECUTION_READINESS.md``.

Compatibility rules
* ``format`` must be ``agnohire-course-package``; ``formatVersion`` is ``MAJOR.MINOR``.
* A reader supports one MAJOR (1). Another major is rejected (``UNSUPPORTED_VERSION``). Any MINOR of
  the supported major is accepted; unknown fields are IGNORED, so a newer minor that only adds
  optional fields still imports. Vendor data belongs under the optional ``extensions`` object.
* Required fields are never added within a major version.

Trust rules
* Nothing in a manifest is an identity or an authorization. Keys that look like tenant, user, role,
  permission or credential data are rejected anywhere in the document (``FORBIDDEN_FIELD``) rather
  than silently ignored, so a package author learns the data is not used. The importing tenant,
  user and permissions always come from the trusted import record.
* Paths are validated with the same rules as ZIP entries (``zip_reader.normalize_entry_path``).
"""

import json
import re
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.modules.lms.content_rules import (
    LESSON_TYPES,
    MAX_LESSONS_PER_COURSE,
    MAX_MODULES_PER_COURSE,
    MAX_RESOURCES,
    MAX_SECTIONS_PER_MODULE,
    clean_http_url,
    clean_markdown,
)
from app.modules.lms.filetypes import file_type_for
from app.modules.lms.markdown_images import check_body_images
from app.modules.lms.services.zip_reader import (
    Issue,
    ZipEntry,
    ZipLimits,
    display,
    normalize_entry_path,
    path_message,
)

FORMAT_NAME = "agnohire-course-package"
MANIFEST_NAME = "manifest.json"
SUPPORTED_MAJOR = 1
BODY_FILE_EXTENSION = "md"
MAX_BODY_FILE_BYTES = 400 * 1024  # 100,000 characters can need up to 4 bytes each in UTF-8
LEARNING_OBJECTIVE_MAX = 300
MAX_OBJECTIVES = 50

# Normalised (lower-case, no "_" or "-") key names that must never appear in a manifest.
FORBIDDEN_KEYS = frozenset(
    {
        "tenant",
        "tenantid",
        "institutionid",
        "user",
        "userid",
        "owner",
        "ownerid",
        "createdby",
        "updatedby",
        "membership",
        "membershipid",
        "role",
        "roles",
        "roleid",
        "permission",
        "permissions",
        "authorization",
        "token",
        "password",
        "secret",
    }
)

Key = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")]
Title = Annotated[str, Field(min_length=1, max_length=200)]
LessonType = Literal["text", "document", "video", "link"]
assert set(LESSON_TYPES) == {"text", "document", "video", "link"}  # keep in step with the service


class _Base(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=False,
        extra="ignore",  # forward compatibility: newer minors may add optional fields
        str_strip_whitespace=True,
    )


class ResourceM(_Base):
    kind: Literal["file", "link"]
    path: str | None = None
    url: str | None = None
    title: Title
    primary: bool = False
    downloadable: bool = False

    @field_validator("url")
    @classmethod
    def _url(cls, value: str | None) -> str | None:
        return None if value is None else clean_http_url(value)

    @model_validator(mode="after")
    def _target(self) -> "ResourceM":
        if self.kind == "link" and (self.url is None or self.path is not None):
            raise ValueError("A link resource needs a url and no path")
        if self.kind == "file" and (self.path is None or self.url is not None):
            raise ValueError("A file resource needs a path and no url")
        return self


class LessonM(_Base):
    key: Key
    title: Title
    type: LessonType
    body_markdown: str | None = None
    body_file: str | None = None
    duration_minutes: int | None = Field(default=None, ge=0, le=100_000)
    resources: list[ResourceM] = Field(default_factory=list, max_length=MAX_RESOURCES)

    @field_validator("body_markdown")
    @classmethod
    def _body(cls, value: str | None) -> str | None:
        return None if value is None else clean_markdown(value)

    @model_validator(mode="after")
    def _checks(self) -> "LessonM":
        if self.body_markdown is not None and self.body_file is not None:
            raise ValueError("Use bodyMarkdown or bodyFile, not both")
        if sum(1 for r in self.resources if r.primary) > 1:
            raise ValueError("Only one resource can be primary")
        return self


class SectionM(_Base):
    key: Key
    title: Title
    description: str | None = Field(default=None, max_length=2000)
    lessons: list[LessonM] = Field(default_factory=list)


class ModuleM(_Base):
    key: Key
    title: Title
    description: str | None = Field(default=None, max_length=2000)
    lessons: list[LessonM] = Field(default_factory=list)  # lessons outside any section
    sections: list[SectionM] = Field(default_factory=list, max_length=MAX_SECTIONS_PER_MODULE)


class CourseM(_Base):
    code: str = Field(min_length=1, max_length=50)
    title: Title
    summary: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    learning_objectives: list[Annotated[str, Field(max_length=LEARNING_OBJECTIVE_MAX)]] = Field(
        default_factory=list, max_length=MAX_OBJECTIVES
    )
    duration: str | None = Field(default=None, max_length=64)
    thumbnail_url: str | None = Field(default=None, max_length=1000)
    category_code: str | None = Field(default=None, max_length=50)  # matched later, never created
    modules: list[ModuleM] = Field(min_length=1, max_length=MAX_MODULES_PER_COURSE)

    @field_validator("thumbnail_url")
    @classmethod
    def _thumb(cls, value: str | None) -> str | None:
        return None if value is None else clean_http_url(value)


class PackageM(_Base):
    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    generator: str | None = Field(default=None, max_length=100)
    exported_at: datetime | None = None


class Manifest(_Base):
    format: Literal["agnohire-course-package"]
    format_version: str = Field(pattern=r"^\d{1,3}\.\d{1,3}$")
    package: PackageM | None = None
    course: CourseM
    extensions: dict[str, Any] | None = None  # vendor data; stored nowhere, never interpreted

    @property
    def major(self) -> int:
        return int(self.format_version.split(".", 1)[0])


# ----------------------------------------------------------------------------- parsing
def _normal(key: str) -> str:
    return key.lower().replace("_", "").replace("-", "")


def find_forbidden_keys(node: Any, path: str = "$") -> list[str]:
    """Paths of identity/authorization-like keys anywhere in the document."""
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}"
            if _normal(str(key)) in FORBIDDEN_KEYS:
                found.append(here)
            found.extend(find_forbidden_keys(value, here))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            found.extend(find_forbidden_keys(value, f"{path}[{index}]"))
    return found


def _loc(error: Any) -> str:
    parts = []
    for item in error["loc"]:
        parts.append(f"[{item}]" if isinstance(item, int) else f".{item}")
    return "$" + "".join(parts)


def parse_manifest(raw: bytes) -> tuple[Manifest | None, list[Issue]]:
    """Decode, scan and validate the manifest. Returns (manifest, issues); no manifest on errors."""
    try:
        text = raw.decode("utf-8-sig")
        document = json.loads(text)
    except (UnicodeDecodeError, ValueError):
        return None, [Issue("MANIFEST_INVALID_JSON", "manifest.json is not valid UTF-8 JSON.")]
    if not isinstance(document, dict):
        return None, [Issue("MANIFEST_INVALID", "manifest.json must contain a JSON object.")]

    issues = [
        Issue("FORBIDDEN_FIELD", "Identity and authorization fields are not accepted.", where)
        for where in find_forbidden_keys(document)[:20]
    ]
    version = document.get("formatVersion")
    if document.get("format") == FORMAT_NAME and isinstance(version, str):
        match = re.match(r"^(\d{1,3})\.\d{1,3}$", version)
        if match and int(match.group(1)) != SUPPORTED_MAJOR:
            issues.append(
                Issue(
                    "UNSUPPORTED_VERSION",
                    f"Format version {version} is not supported (supported major: "
                    f"{SUPPORTED_MAJOR}).",
                    "$.formatVersion",
                )
            )
    if issues:
        return None, issues
    try:
        return Manifest.model_validate(document), []
    except ValidationError as exc:
        return None, [
            Issue("MANIFEST_INVALID", str(error["msg"])[:200], _loc(error))
            for error in exc.errors()[:30]
        ]


# ----------------------------------------------------------------------------- cross-checks
def all_lessons(manifest: Manifest) -> list[tuple[str, LessonM]]:
    """(location, lesson) in document order."""
    out: list[tuple[str, LessonM]] = []
    for mi, module in enumerate(manifest.course.modules):
        base = f"$.course.modules[{mi}]"
        out += [(f"{base}.lessons[{li}]", lesson) for li, lesson in enumerate(module.lessons)]
        for si, section in enumerate(module.sections):
            out += [
                (f"{base}.sections[{si}].lessons[{li}]", lesson)
                for li, lesson in enumerate(section.lessons)
            ]
    return out


def declared_file_paths(lesson: LessonM, limits: ZipLimits) -> set[str]:
    """Casefolded package paths of a lesson's file resources (the images it may embed)."""
    out: set[str] = set()
    for resource in lesson.resources:
        if resource.kind == "file" and resource.path:
            try:
                out.add(normalize_entry_path(resource.path, is_dir=False, limits=limits).casefold())
            except ValueError:
                continue  # reported by check_manifest as an invalid path
    return out


def check_manifest(
    manifest: Manifest, files: dict[str, ZipEntry], limits: ZipLimits
) -> tuple[list[Issue], dict[str, Any]]:
    """Cross-check a parsed manifest with the archive's files (``files`` maps path -> entry).

    Returns (issues, summary). Every file entry must be the manifest or referenced from it.
    """
    issues: list[Issue] = []
    lessons = all_lessons(manifest)
    sections = [s for m in manifest.course.modules for s in m.sections]
    if len(lessons) > MAX_LESSONS_PER_COURSE:
        issues.append(
            Issue(
                "TOO_MANY_LESSONS",
                f"A course can have at most {MAX_LESSONS_PER_COURSE} lessons.",
                "$.course",
            )
        )

    for label, keys in (
        ("module", [m.key for m in manifest.course.modules]),
        ("section", [s.key for s in sections]),
        ("lesson", [lesson.key for _, lesson in lessons]),
    ):
        seen: set[str] = set()
        for key in keys:
            if key.casefold() in seen:
                issues.append(Issue("DUPLICATE_KEY", f"Duplicate {label} key.", f"{label}:{key}"))
            seen.add(key.casefold())

    referenced: set[str] = {MANIFEST_NAME}
    file_resources = 0
    link_resources = 0

    def resolve(raw: str, where: str) -> ZipEntry | None:
        try:
            path = normalize_entry_path(raw, is_dir=False, limits=limits)
        except ValueError as exc:
            issues.append(Issue(str(exc), path_message(str(exc)), where))
            return None
        entry = files.get(path.casefold())
        if entry is None:
            issues.append(Issue("MISSING_FILE", "A referenced file is not in the package.", where))
            return None
        referenced.add(entry.path.casefold())
        return entry

    for where, lesson in lessons:
        if lesson.body_file is not None:
            entry = resolve(lesson.body_file, f"{where}.bodyFile")
            if entry is not None:
                if entry.path.rsplit(".", 1)[-1].lower() != BODY_FILE_EXTENSION:
                    issues.append(
                        Issue(
                            "TYPE_NOT_ALLOWED", "bodyFile must be a .md file.", display(entry.path)
                        )
                    )
                elif entry.size > MAX_BODY_FILE_BYTES:
                    issues.append(
                        Issue("ENTRY_TOO_LARGE", "The lesson body file is too large.", entry.path)
                    )
        if lesson.body_markdown:
            issues.extend(
                check_body_images(
                    lesson.body_markdown, "", declared_file_paths(lesson, limits), limits, where
                )
            )
        used: set[str] = set()
        for ri, resource in enumerate(lesson.resources):
            at = f"{where}.resources[{ri}]"
            if resource.kind == "link":
                link_resources += 1
                if (
                    not limits.allow_http_links
                    and resource.url is not None
                    and resource.url.lower().startswith("http://")
                ):
                    issues.append(
                        Issue(
                            "INSECURE_LINK",
                            "Package links must use https:// (plain http:// is not allowed).",
                            f"{at}.url",
                        )
                    )
                continue
            file_resources += 1
            assert resource.path is not None
            entry = resolve(resource.path, f"{at}.path")
            if entry is None:
                continue
            if entry.path.casefold() in used:
                issues.append(Issue("DUPLICATE_RESOURCE", "The same file is attached twice.", at))
            used.add(entry.path.casefold())
            try:
                file_type = file_type_for(entry.path.rsplit(".", 1)[-1].lower())
            except ValueError as exc:
                issues.append(Issue("TYPE_NOT_ALLOWED", str(exc)[:200], display(entry.path)))
                continue
            if file_type.category == "video" and entry.size > limits.max_video_bytes:
                issues.append(
                    Issue(
                        "VIDEO_TOO_LARGE",
                        f"A bundled video can be at most {limits.max_video_bytes // (1024 * 1024)} MB; "
                        "host larger videos externally and add an https link.",
                        display(entry.path),
                    )
                )
            if resource.primary and lesson.type in ("document", "video"):
                if file_type.category != lesson.type:
                    issues.append(
                        Issue(
                            "PRIMARY_TYPE_MISMATCH",
                            f"The primary file of a {lesson.type} lesson must be a "
                            f"{lesson.type} file.",
                            at,
                        )
                    )

    for key, entry in files.items():
        if key not in referenced:
            issues.append(
                Issue(
                    "UNREFERENCED_ENTRY", "The file is not referenced by the manifest.", entry.path
                )
            )

    summary = {
        "format": manifest.format,
        "formatVersion": manifest.format_version,
        "course": {"code": manifest.course.code, "title": manifest.course.title},
        "counts": {
            "modules": len(manifest.course.modules),
            "sections": len(sections),
            "lessons": len(lessons),
            "fileResources": file_resources,
            "linkResources": link_resources,
        },
    }
    return issues, summary

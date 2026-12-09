"""Stage 9 (part): structural self-check of the produced package.

A local re-statement of the importer's rules (``import_format.parse_manifest`` / ``check_manifest``,
``content_rules``, ``markdown_images``, ``zip_reader.normalize_entry_path``, ``build_dataset.check``),
written here so the converter never imports backend code. It is a guard, not a replacement: the
authoritative validation is the backend's own (catalogue validator, Phase 2).
"""

import json
import re
from pathlib import Path
from typing import Any

from .limits import Limits
from .media import BY_EXTENSION, IMAGE_EXTENSIONS, extension_of

FORBIDDEN_KEYS = frozenset({
    "tenant", "tenantid", "institutionid", "user", "userid", "owner", "ownerid", "createdby", "updatedby",
    "membership", "membershipid", "role", "roles", "roleid", "permission", "permissions", "authorization",
    "token", "password", "secret",
})  # fmt: skip  (copy of import_format.FORBIDDEN_KEYS)
_KEY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_CODE_SPAN = re.compile(r"(`+)(?:.+?)\1")
_IMAGE = re.compile(
    r"!\[(?P<alt>[^\]\n]*)\]\(\s*(?P<dest><[^>\n]*>|[^()\s]*)(?P<title>\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)"
)
_LESSON_TYPES = ("text", "document", "video", "link")


def forbidden_keys(node: Any, path: str = "$") -> list[str]:
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if str(key).lower().replace("_", "").replace("-", "") in FORBIDDEN_KEYS:
                found.append(f"{path}.{key}")
            found.extend(forbidden_keys(value, f"{path}.{key}"))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            found.extend(forbidden_keys(value, f"{path}[{index}]"))
    return found


def package_path_ok(path: str, limits: Limits) -> bool:
    if not path or "\\" in path or path.startswith("/") or len(path) > limits.package_max_path_chars:
        return False
    segments = path.split("/")
    return len(segments) <= limits.package_max_path_depth and all(
        s not in ("", ".", "..") and _SEGMENT.match(s) for s in segments
    )


def image_refs(text: str) -> list[str]:
    """Image destinations outside fenced code and inline code (same scan as the importer)."""
    out: list[str] = []
    fence: tuple[str, int] | None = None
    for line in text.splitlines():
        match = _FENCE.match(line)
        if fence is None:
            if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
                fence = (match.group(1)[0], len(match.group(1)))
                continue
        else:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= fence[1] and not match.group(2).strip():
                fence = None
            continue
        masked = _CODE_SPAN.sub(lambda m: " " * len(m.group(0)), line)
        for found in _IMAGE.finditer(masked):
            dest = found.group("dest")
            out.append(dest[1:-1] if dest.startswith("<") and dest.endswith(">") else dest)
    return out


def _resolve(dest: str, base_dir: str) -> str | None:
    if not dest or dest.startswith(("/", "//")) or re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*:", dest):
        return None
    parts = [p for p in base_dir.split("/") if p]
    for segment in dest.split("/"):
        if segment == "..":
            if not parts:
                return None
            parts.pop()
        elif segment in (".",):
            continue
        elif segment == "":
            return None
        else:
            parts.append(segment)
    return "/".join(parts)


def check_package(manifest: dict[str, Any], manifest_bytes: bytes, package_dir: Path, limits: Limits) -> list[str]:
    problems: list[str] = []
    add = problems.append
    if len(manifest_bytes) > limits.package_max_manifest_bytes:
        add(f"manifest.json is {len(manifest_bytes)} bytes (limit {limits.package_max_manifest_bytes})")
    try:
        json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        add("manifest.json is not valid UTF-8 JSON")
    for where in forbidden_keys(manifest)[:20]:
        add(f"forbidden key {where}")
    if manifest.get("format") != "agnohire-course-package" or not re.fullmatch(r"1\.\d{1,3}", str(manifest.get("formatVersion"))):
        add("format/formatVersion must be agnohire-course-package 1.x")
    course = manifest.get("course") or {}
    if not (1 <= len(str(course.get("code", ""))) <= 50):
        add("course.code must be 1-50 characters")
    if not (1 <= len(str(course.get("title", ""))) <= limits.max_title_chars):
        add("course.title must be 1-200 characters")
    modules = course.get("modules") or []
    if not (1 <= len(modules) <= limits.max_modules):
        add(f"course needs 1-{limits.max_modules} modules (has {len(modules)})")

    referenced: set[str] = {"manifest.json"}
    seen = {"module": set(), "section": set(), "lesson": set()}  # type: dict[str, set[str]]
    lesson_total = 0

    def key_ok(kind: str, key: Any) -> None:
        if not isinstance(key, str) or not _KEY.match(key):
            add(f"invalid {kind} key {key!r}")
            return
        if key.casefold() in seen[kind]:
            add(f"duplicate {kind} key {key}")
        seen[kind].add(key.casefold())

    def title_ok(where: str, value: Any) -> None:
        if not isinstance(value, str) or not (1 <= len(value.strip()) <= limits.max_title_chars):
            add(f"{where}: title must be 1-{limits.max_title_chars} characters")

    for module in modules:
        key_ok("module", module.get("key"))
        title_ok(f"module {module.get('key')}", module.get("title"))
        sections = module.get("sections") or []
        if len(sections) > limits.max_sections_per_module:
            add(f"module {module.get('key')}: more than {limits.max_sections_per_module} sections")
        groups = [module.get("lessons") or []] + [s.get("lessons") or [] for s in sections]
        for section in sections:
            key_ok("section", section.get("key"))
            title_ok(f"section {section.get('key')}", section.get("title"))
            if len(section.get("description") or "") > limits.max_description_chars:
                add(f"section {section.get('key')}: description too long")
        for lessons in groups:
            for lesson in lessons:
                lesson_total += 1
                problems.extend(_check_lesson(lesson, package_dir, limits, referenced))
                key_ok("lesson", lesson.get("key"))
    if lesson_total > limits.max_lessons:
        add(f"course has {lesson_total} lessons (limit {limits.max_lessons})")

    on_disk = sorted(p.relative_to(package_dir).as_posix() for p in package_dir.rglob("*") if p.is_file())
    if len(on_disk) > limits.package_max_entries:
        add(f"package has {len(on_disk)} files (limit {limits.package_max_entries})")
    for rel in on_disk:
        if rel.casefold() not in {r.casefold() for r in referenced}:
            add(f"{rel}: not referenced by the manifest")
        if not package_path_ok(rel, limits):
            add(f"{rel}: path not allowed in a package")
    return problems


def _check_lesson(lesson: dict[str, Any], package_dir: Path, limits: Limits, referenced: set[str]) -> list[str]:
    problems: list[str] = []
    key = lesson.get("key")
    where = f"lesson {key}"
    if not isinstance(lesson.get("title"), str) or not (1 <= len(lesson["title"].strip()) <= limits.max_title_chars):
        problems.append(f"{where}: title must be 1-{limits.max_title_chars} characters")
    lesson_type = lesson.get("type")
    if lesson_type not in _LESSON_TYPES:
        problems.append(f"{where}: unknown type {lesson_type!r}")
    resources = lesson.get("resources") or []
    if len(resources) > limits.max_resources_per_lesson:
        problems.append(f"{where}: more than {limits.max_resources_per_lesson} resources")
    primaries = [r for r in resources if r.get("primary")]
    if len(primaries) > 1:
        problems.append(f"{where}: more than one primary resource")
    body = ""
    body_file = lesson.get("bodyFile")
    if body_file is not None:
        if not package_path_ok(body_file, limits) or not body_file.endswith(".md"):
            problems.append(f"{where}: invalid bodyFile")
        else:
            path = package_dir.joinpath(*body_file.split("/"))
            if not path.is_file():
                problems.append(f"{where}: bodyFile missing")
            else:
                referenced.add(body_file)
                raw = path.read_bytes()
                if len(raw) > limits.max_body_bytes:
                    problems.append(f"{where}: body file over {limits.max_body_bytes} bytes")
                try:
                    body = raw.decode("utf-8")
                except UnicodeDecodeError:
                    problems.append(f"{where}: body is not UTF-8")
                if "\x00" in body or len(body) > limits.max_markdown_chars:
                    problems.append(f"{where}: body has NUL or exceeds {limits.max_markdown_chars} characters")
    declared_images: set[str] = set()
    used: set[str] = set()
    for index, resource in enumerate(resources):
        at = f"{where} resource {index}"
        title = resource.get("title")
        if not isinstance(title, str) or not (1 <= len(title.strip()) <= limits.max_title_chars):
            problems.append(f"{at}: title must be 1-{limits.max_title_chars} characters")
        if resource.get("kind") == "link":
            url = resource.get("url") or ""
            if not url.lower().startswith("https://") or len(url) > limits.max_url_chars or re.search(r"\s", url):
                problems.append(f"{at}: link must be an https:// URL")
            continue
        if resource.get("kind") != "file":
            problems.append(f"{at}: kind must be file or link")
            continue
        path = resource.get("path") or ""
        if not package_path_ok(path, limits):
            problems.append(f"{at}: invalid path")
            continue
        disk = package_dir.joinpath(*path.split("/"))
        if not disk.is_file():
            problems.append(f"{at}: file missing")
            continue
        if path.casefold() in used:
            problems.append(f"{at}: the same file is attached twice")
        used.add(path.casefold())
        referenced.add(path)
        ext = extension_of(path)
        file_type = BY_EXTENSION.get(ext)
        if file_type is None:
            problems.append(f"{at}: file type .{ext} not allowed")
            continue
        size = disk.stat().st_size
        if file_type.category == "video" and size > limits.package_max_video_bytes:
            problems.append(f"{at}: bundled video over the size limit")
        elif size > limits.package_max_file_bytes:
            problems.append(f"{at}: file over the size limit")
        with disk.open("rb") as handle:
            if not file_type.matches(handle.read(4096)):
                problems.append(f"{at}: content does not match .{ext}")
        if ext in IMAGE_EXTENSIONS:
            declared_images.add(path.casefold())
        if resource.get("primary") and lesson_type in ("document", "video") and file_type.category != lesson_type:
            problems.append(f"{at}: primary file of a {lesson_type} lesson must be a {lesson_type} file")
    primary_kind = primaries[0].get("kind") if primaries else None
    if lesson_type == "text" and not body.strip():
        problems.append(f"{where}: a text lesson needs content")
    if lesson_type == "link" and primary_kind != "link":
        problems.append(f"{where}: a link lesson needs a primary link")
    if lesson_type == "video" and primary_kind is None:
        problems.append(f"{where}: a video lesson needs a primary resource")
    if lesson_type == "document" and primary_kind != "file":
        problems.append(f"{where}: a document lesson needs a primary file")
    base = body_file.rsplit("/", 1)[0] if body_file and "/" in body_file else ""
    for dest in image_refs(body):
        resolved = _resolve(dest, base)
        if resolved is None or not package_path_ok(resolved, limits):
            problems.append(f"{where}: image reference {dest[:60]!r} is not a package path")
        elif extension_of(resolved) not in IMAGE_EXTENSIONS:
            problems.append(f"{where}: image {resolved} is not an allowed image type")
        elif resolved.casefold() not in declared_images:
            problems.append(f"{where}: image {resolved} is not one of the lesson's file resources")
    return problems

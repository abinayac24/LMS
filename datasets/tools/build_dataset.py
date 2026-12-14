#!/usr/bin/env python3
"""Reusable dataset packer (standard library only; nothing course-specific).

    python datasets/tools/build_dataset.py datasets/courses/<key> [--version 1.0]

Reads ``<dataset>/package/`` (``manifest.json``, ``lessons/**.md``, ``files/**``), runs the
platform's file-size / link policy locally, and writes a deterministic ZIP plus its checksum:

    <dataset>/dist/<key>-agnohire-course-package-v<version>.zip
    <dataset>/dist/<same>.zip.sha256            ("<hex digest>  <file name>", sha256sum format)

Policy (mirrors ``datasets/PACKAGE_STANDARD.md`` and the importer; the importer is authoritative):
bundled video <= 50 MB, any other file <= 100 MB, link resources must be https://, only the
allowed extensions. An existing ZIP of the same name is NEVER overwritten (bump the version).
"""

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # reproducible archives
MAX_VIDEO = 50 * 1024 * 1024
MAX_FILE = 100 * 1024 * 1024
VIDEO_EXT = {"mp4", "webm"}
ALLOWED_EXT = {
    "pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt", "csv",
    "png", "jpg", "jpeg", "gif", "webp", "mp4", "webm", "md", "json",
}  # fmt: skip


def lessons_of(course: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for module in course.get("modules", []):
        out.extend(module.get("lessons", []))
        for section in module.get("sections", []):
            out.extend(section.get("lessons", []))
    return out


def check(package: Path) -> list[str]:
    manifest_path = package / "manifest.json"
    if not manifest_path.is_file():
        return [f"missing {manifest_path}"]
    problems: list[str] = []
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "agnohire-course-package":
        problems.append('manifest "format" must be "agnohire-course-package"')
    for lesson in lessons_of(manifest.get("course", {})):
        for resource in lesson.get("resources", []):
            url = resource.get("url")
            if url and url.lower().startswith("http://"):
                problems.append(f"{lesson.get('key')}: link must be https:// ({url})")
    for path in sorted(p for p in package.rglob("*") if p.is_file()):
        rel = path.relative_to(package).as_posix()
        ext = path.suffix.lstrip(".").lower()
        if ext not in ALLOWED_EXT:
            problems.append(f"{rel}: file type .{ext} is not allowed")
        size = path.stat().st_size
        if ext in VIDEO_EXT and size > MAX_VIDEO:
            problems.append(f"{rel}: bundled video over 50 MB; host it and link it with https")
        elif size > MAX_FILE:
            problems.append(f"{rel}: file over 100 MB")
    return problems


def _version(dataset: Path, given: str | None) -> str:
    if given:
        return given
    meta = dataset / "catalog.json"
    if meta.is_file():
        found = json.loads(meta.read_text(encoding="utf-8")).get("version")
        if isinstance(found, str) and found:
            return found
    raise SystemExit('Give --version (or set "version" in catalog.json)')


def build(dataset: Path, version: str | None) -> Path:
    package = dataset / "package"
    problems = check(package)
    if problems:
        raise SystemExit("Package policy problems:\n  " + "\n  ".join(problems))
    dist = dataset / "dist"
    dist.mkdir(exist_ok=True)
    name = f"{dataset.name}-agnohire-course-package-v{_version(dataset, version)}.zip"
    target = dist / name
    if target.exists():
        raise SystemExit(f"{target} exists and is never overwritten: use a new --version")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(p for p in package.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(path.relative_to(package).as_posix(), FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (dist / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="ascii")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Pack a dataset into a catalogue ZIP")
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--version")
    args = parser.parse_args()
    print(build(args.dataset.resolve(), args.version))
    return 0


if __name__ == "__main__":
    sys.exit(main())

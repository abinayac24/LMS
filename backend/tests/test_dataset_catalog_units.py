"""Unit tests for the platform dataset catalogue (no database, no server): folder scanning, package
validation, checksum verification, version selection and the import-ready rule.

(Written but not executed when authored: the task that created them forbade running tests.)
"""

import asyncio
import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.modules.lms.services import dataset_catalog as catalog
import pytest

pytestmark = pytest.mark.usefixtures("empty_trust")

PDF = b"%PDF-1.4\n" + b"0" * 64


def manifest(code: str = "TST-101", title: str = "Test Course") -> dict[str, Any]:
    return {
        "format": "agnohire-course-package",
        "formatVersion": "1.0",
        "package": {"generator": "unit-test", "exportedAt": "2026-12-01T00:00:00Z"},
        "course": {
            "code": code,
            "title": title,
            "summary": "A short summary.",
            "description": "A longer description of the course.",
            "learningObjectives": ["Learn a thing"],
            "duration": "2 hours",
            "modules": [
                {
                    "key": "m1",
                    "title": "Module one",
                    "sections": [
                        {
                            "key": "s1",
                            "title": "Section",
                            "lessons": [
                                {
                                    "key": "l1",
                                    "title": "Lesson",
                                    "type": "document",
                                    "bodyFile": "lessons/l1.md",
                                    "resources": [
                                        {
                                            "kind": "file",
                                            "path": "files/guide.pdf",
                                            "title": "Guide",
                                            "primary": True,
                                        },
                                        {
                                            "kind": "link",
                                            "url": "https://example.com",
                                            "title": "Docs",
                                        },
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ],
        },
    }


def zip_bytes(
    document: dict[str, Any] | None = None, extra: dict[str, bytes] | None = None
) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(document or manifest()))
        z.writestr("lessons/l1.md", "# Lesson\n")
        z.writestr("files/guide.pdf", PDF)
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return out.getvalue()


def add(
    base: Path,
    key: str,
    data: bytes | None = None,
    *,
    name: str | None = None,
    digest: str | None = "ok",
    meta: dict[str, Any] | None = None,
) -> Path:
    data = zip_bytes() if data is None else data
    name = name or f"{key}-v1.2.zip"
    dist = base / key / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / name).write_bytes(data)
    if digest is not None:
        value = hashlib.sha256(data).hexdigest() if digest == "ok" else digest
        (dist / f"{name}.sha256").write_text(f"{value}  {name}\n", encoding="ascii")
    if meta is not None:
        (base / key / "catalog.json").write_text(json.dumps(meta), encoding="utf-8")
    return dist / name


def settings_for(base: Path) -> Settings:
    # the required values (database, redis, secrets) come from the test environment (conftest)
    return Settings(_env_file=None, default_dataset_dir=str(base))  # type: ignore[call-arg]


def listing(base: Path) -> dict[str, catalog.CatalogEntry]:
    entries = asyncio.run(catalog.alist_catalog(settings_for(base)))
    return {e.key: e for e in entries}


def test_a_valid_package_is_import_ready_with_metadata(tmp_path: Path) -> None:
    add(
        tmp_path,
        "tst-course",
        meta={"subject": "Programming", "level": "Beginner", "tags": ["a", "b"]},
    )
    e = listing(tmp_path)["tst-course"]
    assert (
        e.import_ready and e.problems == () and e.validation == "valid" and e.checksum == "verified"
    )
    assert (e.title, e.course_code, e.version) == (
        "Test Course",
        "TST-101",
        "1.2",
    )  # -v1.2 in the name
    assert (e.subject, e.level, e.tags) == ("Programming", "Beginner", ("a", "b"))
    assert (
        e.description == "A longer description of the course." and e.summary == "A short summary."
    )
    assert e.counts == {
        "modules": 1, "sections": 1, "lessons": 1, "fileResources": 1, "linkResources": 1,
    }  # fmt: skip
    assert {c["key"] for c in e.content_types} == {"markdown", "document", "link"}
    assert e.outline == ({"title": "Module one", "sections": 1, "lessons": 1},)
    dataset = e.as_default()
    assert dataset is not None and dataset.sha256 == e.sha256 and dataset.course_code == "TST-101"


def test_metadata_is_optional_and_a_catalog_json_title_wins(tmp_path: Path) -> None:
    add(tmp_path, "plain")
    add(
        tmp_path,
        "titled",
        meta={"title": "Registry Title", "courseCode": "REG-1", "version": "3.0"},
    )
    entries = listing(tmp_path)
    assert entries["plain"].subject is None and entries["plain"].import_ready
    assert (entries["titled"].title, entries["titled"].course_code, entries["titled"].version) == (
        "Registry Title", "REG-1", "3.0",
    )  # fmt: skip


def test_a_checksum_mismatch_or_missing_sidecar_is_never_import_ready(tmp_path: Path) -> None:
    add(tmp_path, "bad-sum", digest="0" * 64)
    add(tmp_path, "no-sum", digest=None)
    add(tmp_path, "junk-sum", digest="not-a-digest")
    entries = listing(tmp_path)
    assert (
        entries["bad-sum"].problems == ("CHECKSUM_MISMATCH",)
        and entries["bad-sum"].checksum == "mismatch"
    )
    assert (
        entries["no-sum"].problems == ("CHECKSUM_MISSING",)
        and entries["no-sum"].checksum == "missing"
    )
    assert entries["junk-sum"].problems == ("CHECKSUM_INVALID",)
    assert not any(e.import_ready or e.as_default() for e in entries.values())
    assert asyncio.run(catalog.alist_default_datasets(settings_for(tmp_path))) == []


def test_an_invalid_package_is_listed_with_issues_but_not_import_ready(tmp_path: Path) -> None:
    unreferenced = zip_bytes(extra={"extra.txt": b"x"})  # the importer rejects unreferenced entries
    add(tmp_path, "unref", unreferenced)
    broken = manifest()
    broken["course"]["modules"][0]["sections"][0]["lessons"][0]["resources"][0]["path"] = (
        "files/missing.pdf"
    )
    add(tmp_path, "missing-file", zip_bytes(broken))
    add(tmp_path, "not-a-zip", b"this is not a zip file at all")
    entries = listing(tmp_path)
    for key, code in (("unref", "UNREFERENCED_ENTRY"), ("missing-file", "MISSING_FILE")):
        e = entries[key]
        assert not e.import_ready and e.validation == "invalid" and "PACKAGE_INVALID" in e.problems
        assert code in {i["code"] for i in e.issues}
        assert e.checksum == "verified"  # a valid digest does not make an invalid package usable
    assert not entries["not-a-zip"].import_ready and entries["not-a-zip"].validation == "invalid"


def test_missing_and_ambiguous_packages_are_reported(tmp_path: Path) -> None:
    (tmp_path / "empty" / "dist").mkdir(parents=True)
    add(tmp_path, "two", name="two-v1.0.zip")
    add(tmp_path, "two", zip_bytes(manifest("TWO-2", "Two v2")), name="two-v2.0.zip")
    entries = listing(tmp_path)
    assert entries["empty"].problems == ("PACKAGE_MISSING",) and not entries["empty"].import_ready
    assert entries["two"].problems == ("PACKAGE_AMBIGUOUS",) and not entries["two"].import_ready
    assert [v["version"] for v in entries["two"].versions] == ["1.0", "2.0"]


def test_catalog_json_can_name_the_current_version_among_several(tmp_path: Path) -> None:
    add(tmp_path, "two", name="two-v1.0.zip", meta={"package": "two-v2.0.zip"})
    add(tmp_path, "two", zip_bytes(manifest("TWO-2", "Two v2")), name="two-v2.0.zip")
    e = listing(tmp_path)["two"]
    assert e.import_ready and e.filename == "two-v2.0.zip" and e.version == "2.0"
    assert [(v["version"], v["current"]) for v in e.versions] == [("1.0", False), ("2.0", True)]
    assert e.title == "Two v2"


def test_folders_that_are_not_datasets_or_have_bad_names_are_ignored(tmp_path: Path) -> None:
    (tmp_path / "notes").mkdir()  # no dist/ and no catalog.json
    (tmp_path / "Bad_Name" / "dist").mkdir(parents=True)  # not a valid key
    (tmp_path / "a-file.txt").write_text("x")
    add(tmp_path, "good")
    assert set(listing(tmp_path)) == {"good"}


def test_a_changed_package_is_rechecked_instead_of_served_from_the_cache(tmp_path: Path) -> None:
    path = add(tmp_path, "evolving")
    assert listing(tmp_path)["evolving"].import_ready
    data = zip_bytes(
        extra={"extra.txt": b"x"}
    )  # now invalid; the sidecar still holds the old digest
    path.write_bytes(data)
    e = listing(tmp_path)["evolving"]
    assert not e.import_ready and {"CHECKSUM_MISMATCH", "PACKAGE_INVALID"} <= set(e.problems)


def test_missing_catalogue_folder_and_coding_domain_are_empty(tmp_path: Path) -> None:
    assert asyncio.run(catalog.alist_catalog(settings_for(tmp_path / "nope"))) == []
    add(tmp_path, "good")
    assert asyncio.run(catalog.alist_catalog(settings_for(tmp_path), catalog.CODING)) == []
    assert asyncio.run(catalog.aget_entry(settings_for(tmp_path), "../etc")) is None


def test_the_real_python_fundamentals_package_is_valid_and_matches_its_sidecar() -> None:
    """The repository's only approved package, read in place (never modified)."""
    base = Path(__file__).resolve().parents[2] / "datasets"
    if not (base / "python-fundamentals" / "dist").is_dir():
        return
    e = listing(base)["python-fundamentals"]
    assert e.import_ready, (e.problems, e.issues)
    assert e.course_code == "PYF-101" and e.checksum == "verified" and e.version == "1.0"
    assert e.counts == {
        "modules": 10, "sections": 30, "lessons": 67, "fileResources": 20, "linkResources": 10,
    }  # fmt: skip
    assert (
        e.sha256
        == (base / "python-fundamentals" / "dist" / f"{e.filename}.sha256").read_text().split()[0]
    )

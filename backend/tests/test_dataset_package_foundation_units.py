"""Unit tests (no database) for the dataset package foundation: bundled-video and link policy,
resource handling and the legacy / courses / coding folder layout.

Synthetic packages live in tmp_path; the real ``datasets/`` folder is only read in place.
"""

import asyncio
import copy
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest
from app.core.config import Settings
from app.modules.lms.services import dataset_catalog as catalog
from app.modules.lms.services.zip_reader import ZipLimits

from tests.test_dataset_catalog_units import add, manifest, zip_bytes

pytestmark = pytest.mark.usefixtures("empty_trust")

MB = 1024 * 1024
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 32
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
DOCX = b"PK\x03\x04" + b"\x00" * 32


def settings_for(base: Path, **extra: Any) -> Settings:
    return Settings(_env_file=None, default_dataset_dir=str(base), **extra)  # type: ignore[call-arg]


def listing(base: Path, **extra: Any) -> dict[str, catalog.CatalogEntry]:
    return {e.key: e for e in asyncio.run(catalog.alist_all(settings_for(base, **extra)))}


def lesson(doc: dict[str, Any]) -> dict[str, Any]:
    return doc["course"]["modules"][0]["sections"][0]["lessons"][0]  # type: ignore[no-any-return]


def codes(entry: catalog.CatalogEntry) -> set[str]:
    return {str(i["code"]) for i in entry.issues}


def with_video(size: int) -> bytes:
    doc = manifest()
    lesson(doc)["resources"].append(
        {"kind": "file", "path": "files/clip.mp4", "title": "Clip", "downloadable": False}
    )
    return zip_bytes(doc, {"files/clip.mp4": MP4 + os.urandom(max(size - len(MP4), 0))})


def with_link(url: str) -> bytes:
    doc = copy.deepcopy(manifest())
    lesson(doc)["resources"][1]["url"] = url
    return zip_bytes(doc)


# ----------------------------------------------------------------------------- limits
def test_the_default_video_limit_is_50_mb_and_flows_into_the_zip_limits() -> None:
    assert ZipLimits().max_video_bytes == 50 * MB
    assert ZipLimits().allow_http_links is False
    s = settings_for(Path("."))
    assert s.import_max_video_mb == 50 and s.import_allow_http_links is False
    assert ZipLimits.from_settings(s).max_video_bytes == 50 * MB
    assert (
        ZipLimits.from_settings(settings_for(Path("."), import_max_video_mb=7)).max_video_bytes
        == 7 * MB
    )


def test_a_bundled_video_over_the_limit_is_rejected_with_video_too_large(tmp_path: Path) -> None:
    add(tmp_path, "big", with_video(int(1.2 * MB)))
    e = listing(tmp_path, import_max_video_mb=1)["big"]
    assert not e.import_ready and "PACKAGE_INVALID" in e.problems
    assert "VIDEO_TOO_LARGE" in codes(e)


def test_a_bundled_video_within_the_limit_is_accepted(tmp_path: Path) -> None:
    add(tmp_path, "small", with_video(10_000))
    e = listing(tmp_path)["small"]
    assert e.import_ready, (e.problems, e.issues)
    assert "VIDEO_TOO_LARGE" not in codes(e)
    assert e.counts is not None and e.counts["fileResources"] == 2


# ----------------------------------------------------------------------------- links
def test_http_links_are_rejected_by_default_and_https_links_accepted(tmp_path: Path) -> None:
    add(tmp_path, "plain", with_link("http://example.com/page"))
    add(tmp_path, "secure", with_link("https://example.com/page"))
    found = listing(tmp_path)
    assert "INSECURE_LINK" in codes(found["plain"]) and not found["plain"].import_ready
    assert found["secure"].import_ready and "INSECURE_LINK" not in codes(found["secure"])


def test_http_links_can_be_allowed_deliberately(tmp_path: Path) -> None:
    add(tmp_path, "plain", with_link("http://example.com/page"))
    assert listing(tmp_path, import_allow_http_links=True)["plain"].import_ready


# ----------------------------------------------------------------------------- resources
def test_markdown_images_pdf_and_office_resources_still_validate(tmp_path: Path) -> None:
    doc = manifest()
    section = doc["course"]["modules"][0]["sections"][0]
    section["lessons"].append(
        {
            "key": "l2",
            "title": "Illustrated",
            "type": "text",
            "bodyMarkdown": "Intro\n\n![diagram](files/diagram.png)\n",
            "resources": [
                {"kind": "file", "path": "files/diagram.png", "title": "Diagram"},
                {"kind": "file", "path": "files/slides.docx", "title": "Slides"},
            ],
        }
    )
    extra = {"files/diagram.png": PNG, "files/slides.docx": DOCX}
    add(tmp_path, "rich", zip_bytes(doc, extra))
    e = listing(tmp_path)["rich"]
    assert e.import_ready, (e.problems, e.issues)
    assert e.counts is not None and e.counts["lessons"] == 2 and e.counts["fileResources"] == 3


def test_an_image_url_in_markdown_is_still_refused(tmp_path: Path) -> None:
    doc = manifest()
    doc["course"]["modules"][0]["sections"][0]["lessons"].append(
        {
            "key": "l2",
            "title": "Remote image",
            "type": "text",
            "bodyMarkdown": "![x](https://example.com/x.png)",
        }
    )
    add(tmp_path, "remote", zip_bytes(doc))
    e = listing(tmp_path)["remote"]
    assert not e.import_ready and "IMAGE_EXTERNAL_NOT_ALLOWED" in codes(e)


# ----------------------------------------------------------------------------- layout
def test_legacy_courses_and_coding_folders_are_all_discovered(tmp_path: Path) -> None:
    add(tmp_path, "legacy-one")
    add(tmp_path / "courses", "course-one")
    add(tmp_path / "coding", "coding-one")
    found = listing(tmp_path)
    assert set(found) == {"legacy-one", "course-one", "coding-one"}
    assert found["legacy-one"].domain == "courses" and found["legacy-one"].import_ready
    assert found["course-one"].domain == "courses" and found["course-one"].import_ready
    assert found["coding-one"].domain == "coding"


def test_coding_datasets_are_listed_but_never_importable(tmp_path: Path) -> None:
    add(tmp_path, "ok")
    add(tmp_path / "coding", "coding-one")
    found = listing(tmp_path)
    coding = found["coding-one"]
    assert not coding.import_ready and "PROVIDER_IMPORT_UNSUPPORTED" in coding.problems
    keys_for_import = {
        d.key for d in asyncio.run(catalog.alist_default_datasets(settings_for(tmp_path)))
    }
    assert keys_for_import == {"ok"}
    courses_only = {e.key for e in asyncio.run(catalog.alist_catalog(settings_for(tmp_path)))}
    assert "coding-one" not in courses_only
    in_coding = asyncio.run(catalog.alist_catalog(settings_for(tmp_path), catalog.CODING))
    assert [e.key for e in in_coding] == ["coding-one"]


def test_duplicate_keys_follow_the_documented_precedence(tmp_path: Path) -> None:
    add(tmp_path, "dup", meta={"title": "Legacy copy"})
    add(tmp_path / "courses", "dup", meta={"title": "Courses copy"})
    add(tmp_path / "courses", "dup2", meta={"title": "Courses wins"})
    add(tmp_path / "coding", "dup2", meta={"title": "Coding loses"})
    found = listing(tmp_path)
    assert found["dup"].title == "Legacy copy" and found["dup"].domain == "courses"
    assert found["dup2"].title == "Courses wins" and found["dup2"].domain == "courses"
    assert sum(1 for k in found if k.startswith("dup")) == 2  # one entry per key


def test_the_organising_folders_themselves_are_never_datasets(tmp_path: Path) -> None:
    (tmp_path / "courses" / "dist").mkdir(parents=True)  # looks like a dataset, is not
    (tmp_path / "coding").mkdir()
    (tmp_path / "tools").mkdir()
    add(tmp_path, "real")
    assert set(listing(tmp_path)) == {"real"}


def test_a_catalog_json_domain_still_overrides_the_folder(tmp_path: Path) -> None:
    add(tmp_path / "courses", "forced", meta={"domain": "coding"})
    e = listing(tmp_path)["forced"]
    assert e.domain == "coding" and not e.import_ready


# ----------------------------------------------------------------------------- the real repository
def test_the_real_datasets_folder_still_lists_python_fundamentals_unchanged() -> None:
    base = Path(__file__).resolve().parents[2] / "datasets"
    dist = base / "python-fundamentals" / "dist"
    if not dist.is_dir():
        return
    e = listing(base)["python-fundamentals"]
    assert e.import_ready, (e.problems, e.issues)
    assert e.domain == "courses" and e.course_code == "PYF-101" and e.version == "1.0"
    assert e.sha256 == "6018675c5bd8db525ff3479df0f788f9b8dfb8ec042ba5e5b26b4f7db56d5cfd"
    zip_path = next(dist.glob("*.zip"))
    assert hashlib.sha256(zip_path.read_bytes()).hexdigest() == e.sha256
    # The repository holds exactly these approved native packages: the legacy flat python-fundamentals and the
    # two packages under courses/. tools/ and coding/ add nothing. Each must be complete and import-ready, with
    # the digest the sidecar declares (a changed package must be a deliberate, reviewed edit of this test).
    entries = listing(base)
    assert set(entries) == {"python-fundamentals", "c-programming", "java-basics"}
    expected = {
        "c-programming": (
            "C-101",
            "866bd31d290fa77d2803691dafceb83e56482cc014b2e3f32c9451f4afbe4ef3",
        ),
        "java-basics": (
            "JAV-101",
            "7535115b004f8faad88b4ebd241c6609094b5e73e18a3ec0c9d48d58e9984b03",
        ),
    }
    for key, (code, digest) in expected.items():
        other = entries[key]
        assert other.import_ready, (key, other.problems, other.issues)
        assert other.domain == "courses" and other.course_code == code and other.version == "1.0"
        assert other.sha256 == digest, key
        sidecar = (
            next((base / "courses" / key / "dist").glob("*.zip.sha256")).read_text().split()[0]
        )
        assert sidecar == digest, key
    assert (
        json.loads((base / "python-fundamentals" / "catalog.json").read_text())["version"] == "1.0"
    )

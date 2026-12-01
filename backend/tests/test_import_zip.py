"""Unit tests for the ZIP reader and the package manifest (Phase 2 step 2). Written, NOT yet run.

Archives are built with ``zipfile`` in a temporary directory and read through ``LocalDiskStorage``,
the same ``ObjectStorage`` interface the worker uses. No database or network.
"""

import io
import json
import stat
import zipfile
from pathlib import Path
from typing import Any

import pytest
from app.core.storage import LocalDiskStorage
from app.modules.lms import import_format as fmt
from app.modules.lms.services import zip_reader as zr

LIMITS = zr.ZipLimits()
KEY = "tenants/t/lms/imports/i/package.zip"


def build(
    entries: dict[str, bytes], *, method: int = zipfile.ZIP_DEFLATED, hook: Any = None
) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", method) as archive:
        for name, data in entries.items():
            info = zipfile.ZipInfo(name)
            info.compress_type = method
            if hook is not None:
                hook(name, info)
            archive.writestr(info, data)
    return buffer.getvalue()


def set_cd_flag(data: bytes, name: str, flag: int) -> bytes:
    """Set a general-purpose flag bit in the central-directory record of ``name`` (zipfile resets
    flag bits when writing, so encryption has to be simulated by patching the bytes)."""
    raw = bytearray(data)
    index = 0
    while True:
        index = raw.find(b"PK", index)
        assert index >= 0, name
        name_len = int.from_bytes(raw[index + 28 : index + 30], "little")
        if bytes(raw[index + 46 : index + 46 + name_len]) == name.encode():
            current = int.from_bytes(raw[index + 8 : index + 10], "little")
            raw[index + 8 : index + 10] = (current | flag).to_bytes(2, "little")
            return bytes(raw)
        index += 4


async def store(tmp_path: Path, data: bytes) -> tuple[LocalDiskStorage, int]:
    storage = LocalDiskStorage(tmp_path)
    await storage.put(KEY, data)
    return storage, len(data)


# ------------------------------------------------------------------ paths
@pytest.mark.parametrize(
    "raw",
    [
        "../evil.txt",
        "a/../b.txt",
        "/abs.txt",
        "C:/windows/x.txt",
        "c:evil.txt",
        "//server/share/x.txt",
        "a//b.txt",
        "a\\b.txt",
        "./a.txt",
        "has space.txt",
        "bad\x00name.txt",
        ".hidden",
        "a/" * 12 + "f.txt",
        "x" * 300 + ".txt",
    ],
)
def test_unsafe_names_are_rejected(raw: str) -> None:
    with pytest.raises(ValueError):
        zr.normalize_entry_path(raw, is_dir=False, limits=LIMITS)


def test_safe_names_are_accepted() -> None:
    assert zr.normalize_entry_path("lessons/intro-1.md", is_dir=False, limits=LIMITS) == (
        "lessons/intro-1.md"
    )
    assert zr.normalize_entry_path("lessons/", is_dir=True, limits=LIMITS) == "lessons"


# ------------------------------------------------------------------ inspection
async def test_valid_archive_is_inspected(tmp_path: Path) -> None:
    storage, size = await store(tmp_path, build({"manifest.json": b"{}", "a/b.md": b"# hi"}))
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert not result.issues
    assert {e.path for e in result.files} == {"manifest.json", "a/b.md"}


async def test_garbage_and_truncated_files_are_rejected(tmp_path: Path) -> None:
    storage, size = await store(tmp_path, b"not a zip at all" * 10)
    with pytest.raises(zr.ZipRejected) as err:
        await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert err.value.code == "ZIP_MALFORMED"
    good = build({"manifest.json": b"{}"})
    storage, size = await store(tmp_path, good[:-10])
    with pytest.raises(zr.ZipRejected):
        await zr.inspect_archive(storage, KEY, size, LIMITS)


async def test_unsafe_entries_are_reported_not_skipped(tmp_path: Path) -> None:
    def symlink(name: str, info: zipfile.ZipInfo) -> None:
        if name == "link.md":
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16

    data = build(
        {"ok.md": b"x", "../evil.txt": b"x", "link.md": b"target", "secret.md": b"x"},
        hook=symlink,
    )
    data = set_cd_flag(data, "secret.md", 0x1)
    storage, size = await store(tmp_path, data)
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    codes = {i.code for i in result.issues}
    assert {"ENTRY_PATH_TRAVERSAL", "ENTRY_SYMLINK", "ENTRY_ENCRYPTED"} <= codes


async def test_duplicates_and_case_collisions_are_rejected(tmp_path: Path) -> None:
    buffer = io.BytesIO()
    with pytest.warns(UserWarning):
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("a.md", b"1")
            archive.writestr("a.md", b"2")
            archive.writestr("A.MD", b"3")
    storage, size = await store(tmp_path, buffer.getvalue())
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert [i.code for i in result.issues].count("DUPLICATE_PATH") == 2


async def test_entry_count_limit_is_checked_before_reading_the_directory(tmp_path: Path) -> None:
    data = build({f"f{i}.md": b"x" for i in range(5)})
    storage, size = await store(tmp_path, data)
    with pytest.raises(zr.ZipRejected) as err:
        await zr.inspect_archive(storage, KEY, size, zr.ZipLimits(max_entries=3))
    assert err.value.code == "TOO_MANY_ENTRIES"


async def test_zip_bomb_is_caught_by_the_ratio_limit(tmp_path: Path) -> None:
    data = build({"zeros.txt": b"\0" * (20 * 1024 * 1024)})
    storage, size = await store(tmp_path, data)
    assert size < 100 * 1024
    result = await zr.inspect_archive(storage, KEY, size, zr.ZipLimits(max_ratio=10))
    assert "COMPRESSION_RATIO_EXCEEDED" in {i.code for i in result.issues}
    assert not result.files  # the offending entry is not accepted


async def test_total_size_limit(tmp_path: Path) -> None:
    data = build({"a.txt": b"a" * 5000, "b.txt": b"b" * 5000}, method=zipfile.ZIP_STORED)
    storage, size = await store(tmp_path, data)
    with pytest.raises(zr.ZipRejected) as err:
        await zr.inspect_archive(storage, KEY, size, zr.ZipLimits(max_total_bytes=6000))
    assert err.value.code == "TOTAL_TOO_LARGE"


# ------------------------------------------------------------------ streaming
async def collect(
    storage: LocalDiskStorage, inspection: zr.ZipInspection, entry: zr.ZipEntry, **kw: Any
) -> bytes:
    budget = zr.ExtractionBudget(max_total=kw.pop("max_total", 10**9))
    out = bytearray()
    async for piece in zr.stream_entry(
        storage, KEY, inspection, entry, kw.pop("limits", LIMITS), budget
    ):
        out += piece
    return bytes(out)


async def test_entries_stream_back_exactly(tmp_path: Path) -> None:
    payload = bytes(range(256)) * 400
    for method in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        storage, size = await store(tmp_path, build({"d.bin": payload, "e.md": b""}, method=method))
        inspection = await zr.inspect_archive(storage, KEY, size, LIMITS)
        by_path = {e.path: e for e in inspection.files}
        assert await collect(storage, inspection, by_path["d.bin"]) == payload
        assert await collect(storage, inspection, by_path["e.md"]) == b""


async def test_corrupted_data_fails_the_crc(tmp_path: Path) -> None:
    data = bytearray(build({"a.txt": b"hello world" * 10}, method=zipfile.ZIP_STORED))
    storage, size = await store(tmp_path, bytes(data))
    inspection = await zr.inspect_archive(storage, KEY, size, LIMITS)
    entry = inspection.files[0]
    start = entry.local_offset + 30 + len(entry.raw_name)
    data[start + 3] ^= 0xFF
    storage, size = await store(tmp_path, bytes(data))
    with pytest.raises(zr.EntryRejected) as err:
        await collect(storage, inspection, entry)
    assert err.value.code == "ENTRY_CRC_MISMATCH"


async def test_streamed_bytes_are_checked_against_the_declared_size(tmp_path: Path) -> None:
    storage, size = await store(tmp_path, build({"a.txt": b"x" * 5000}))
    inspection = await zr.inspect_archive(storage, KEY, size, LIMITS)
    entry = inspection.files[0]
    lying = zr.ZipEntry(**{**entry.__dict__, "size": 100})  # header claims 100, stream has 5000
    with pytest.raises(zr.EntryRejected) as err:
        await collect(storage, inspection, lying)
    assert err.value.code == "ENTRY_SIZE_MISMATCH"


async def test_shared_budget_stops_extraction(tmp_path: Path) -> None:
    storage, size = await store(tmp_path, build({"a.txt": b"x" * 5000}, method=zipfile.ZIP_STORED))
    inspection = await zr.inspect_archive(storage, KEY, size, LIMITS)
    with pytest.raises(zr.EntryRejected) as err:
        await collect(storage, inspection, inspection.files[0], max_total=1000)
    assert err.value.code == "TOTAL_TOO_LARGE"


# ------------------------------------------------------------------ manifest
def manifest(**course: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "code": "CS101",
        "title": "Intro",
        "modules": [
            {
                "key": "m1",
                "title": "Module 1",
                "lessons": [
                    {"key": "l1", "title": "Welcome", "type": "text", "bodyMarkdown": "# Hi"}
                ],
            }
        ],
    }
    base.update(course)
    return {"format": fmt.FORMAT_NAME, "formatVersion": "1.0", "course": base}


def parse(document: dict[str, Any]) -> tuple[Any, list[zr.Issue]]:
    return fmt.parse_manifest(json.dumps(document).encode())


def test_minimal_manifest_is_valid_and_unknown_fields_are_ignored() -> None:
    document = manifest()
    document["futureField"] = {"anything": 1}
    document["formatVersion"] = "1.7"
    parsed, issues = parse(document)
    assert parsed is not None and not issues


def test_other_major_versions_are_rejected() -> None:
    document = manifest()
    document["formatVersion"] = "2.0"
    parsed, issues = parse(document)
    assert parsed is None and issues[0].code == "UNSUPPORTED_VERSION"


@pytest.mark.parametrize(
    "key", ["tenantId", "tenant_id", "userId", "createdBy", "roles", "permissions"]
)
def test_identity_and_authorization_fields_are_rejected_anywhere(key: str) -> None:
    document = manifest()
    document["course"]["modules"][0]["lessons"][0][key] = "x"
    parsed, issues = parse(document)
    assert parsed is None and issues[0].code == "FORBIDDEN_FIELD"


def test_schema_errors_are_structured() -> None:
    document = manifest()
    document["course"]["modules"][0]["lessons"][0]["type"] = "quiz"
    parsed, issues = parse(document)
    assert parsed is None and issues[0].code == "MANIFEST_INVALID"
    assert issues[0].path and "lessons" in issues[0].path
    assert fmt.parse_manifest(b"{broken")[1][0].code == "MANIFEST_INVALID_JSON"


async def test_cross_checks_find_missing_unreferenced_and_duplicate_entries(tmp_path: Path) -> None:
    document = manifest()
    lessons = document["course"]["modules"][0]["lessons"]
    lessons.append(
        {
            "key": "l1",  # duplicate key
            "title": "Second",
            "type": "document",
            "bodyFile": "lessons/second.md",
            "resources": [{"kind": "file", "path": "files/missing.pdf", "title": "Missing"}],
        }
    )
    archive = build(
        {
            "manifest.json": json.dumps(document).encode(),
            "lessons/second.md": b"x",
            "extra.txt": b"x",
        }
    )
    storage, size = await store(tmp_path, archive)
    inspection = await zr.inspect_archive(storage, KEY, size, LIMITS)
    parsed, issues = parse(document)
    assert parsed is not None and not issues
    files = {e.path.casefold(): e for e in inspection.files}
    cross, summary = fmt.check_manifest(parsed, files, LIMITS)
    assert {"DUPLICATE_KEY", "MISSING_FILE", "UNREFERENCED_ENTRY"} <= {i.code for i in cross}
    assert summary["counts"]["lessons"] == 2


# ------------------------------------------------------------------ additional security cases
def patch_cd(data: bytes, name: str, offset: int, value: bytes) -> bytes:
    """Overwrite ``value`` at byte ``offset`` of the central-directory record of ``name``."""
    raw = bytearray(data)
    index = 0
    while True:
        index = raw.find(b"PK\x01\x02", index)
        assert index >= 0, name
        name_len = int.from_bytes(raw[index + 28 : index + 30], "little")
        if bytes(raw[index + 46 : index + 46 + name_len]) == name.encode():
            raw[index + offset : index + offset + len(value)] = value
            return bytes(raw)
        index += 4


CD_METHOD, CD_LOCAL_OFFSET = 10, 42


async def test_zip64_markers_are_rejected(tmp_path: Path) -> None:
    data = bytearray(build({"a.md": b"x"}))
    eocd = data.rfind(b"PK\x05\x06")
    data[eocd + 16 : eocd + 20] = b"\xff\xff\xff\xff"  # central directory offset = ZIP64 marker
    storage, size = await store(tmp_path, bytes(data))
    with pytest.raises(zr.ZipRejected) as err:
        await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert err.value.code == "ZIP64_UNSUPPORTED"


async def test_absolute_and_drive_names_inside_an_archive_are_reported(tmp_path: Path) -> None:
    data = build({"ok.md": b"x", "/abs.txt": b"x", "C:/win.txt": b"x", "a/../b.txt": b"x"})
    storage, size = await store(tmp_path, data)
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    codes = {i.code for i in result.issues}
    assert {"ENTRY_PATH_ABSOLUTE", "ENTRY_PATH_TRAVERSAL"} <= codes
    assert [e.path for e in result.files] == ["ok.md"]


async def test_special_files_are_rejected(tmp_path: Path) -> None:
    def fifo(name: str, info: zipfile.ZipInfo) -> None:
        info.create_system = 3
        info.external_attr = (stat.S_IFIFO | 0o644) << 16

    storage, size = await store(tmp_path, build({"pipe.md": b""}, hook=fifo))
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert [i.code for i in result.issues] == ["ENTRY_SPECIAL_FILE"]


async def test_file_and_folder_conflicts_are_reported(tmp_path: Path) -> None:
    storage, size = await store(tmp_path, build({"a": b"x", "a/b.md": b"y"}))
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert "PATH_CONFLICT" in {i.code for i in result.issues}


async def test_unsupported_compression_method_is_rejected(tmp_path: Path) -> None:
    data = patch_cd(build({"a.md": b"x" * 100}), "a.md", CD_METHOD, (12).to_bytes(2, "little"))
    storage, size = await store(tmp_path, data)
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert [i.code for i in result.issues] == ["ENTRY_METHOD_UNSUPPORTED"]


async def test_overlapping_entries_are_rejected(tmp_path: Path) -> None:
    base = build({"a.md": b"first" * 50, "b.md": b"second" * 50}, method=zipfile.ZIP_STORED)
    storage, size = await store(tmp_path, base)
    first = (await zr.inspect_archive(storage, KEY, size, LIMITS)).files[0]
    data = patch_cd(base, "b.md", CD_LOCAL_OFFSET, first.local_offset.to_bytes(4, "little"))
    storage, size = await store(tmp_path, data)
    result = await zr.inspect_archive(storage, KEY, size, LIMITS)
    assert "OVERLAPPING_ENTRIES" in {i.code for i in result.issues}


async def test_local_header_must_agree_with_the_central_directory(tmp_path: Path) -> None:
    base = build({"a.md": b"hello" * 20, "b.md": b"world" * 20}, method=zipfile.ZIP_STORED)
    storage, size = await store(tmp_path, base)
    inspection = await zr.inspect_archive(storage, KEY, size, LIMITS)
    entry = next(e for e in inspection.files if e.path == "a.md")
    data = bytearray(base)
    data[entry.local_offset + 30] ^= 0x01  # first byte of the LOCAL file name no longer matches
    storage, size = await store(tmp_path, bytes(data))
    with pytest.raises(zr.EntryRejected) as err:
        await collect(storage, inspection, entry)
    assert err.value.code == "ZIP_MALFORMED"


async def test_ratio_is_also_enforced_on_the_real_stream(tmp_path: Path) -> None:
    storage, size = await store(tmp_path, build({"zeros.txt": b"\0" * (8 * 1024 * 1024)}))
    inspection = await zr.inspect_archive(storage, KEY, size, zr.ZipLimits(max_ratio=5000))
    assert inspection.files
    with pytest.raises(zr.EntryRejected) as err:
        await collect(storage, inspection, inspection.files[0], limits=zr.ZipLimits(max_ratio=5))
    assert err.value.code == "COMPRESSION_RATIO_EXCEEDED"

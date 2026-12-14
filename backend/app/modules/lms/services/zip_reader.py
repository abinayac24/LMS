"""Safe, request-independent ZIP inspection and streaming extraction (Phase 2 step 2).

Why a purpose-built reader: ``zipfile`` needs a seekable file, but packages live behind the
``ObjectStorage`` protocol (range reads only; S3 later). This module reads the end-of-central-
directory record and the central directory with ranged reads, so the archive is never loaded as a
whole, and decompresses one entry at a time as a bounded stream.

Everything here is a defence in depth. Nothing is trusted from the archive:

* entry names are normalised and validated (``normalize_entry_path``); only names that are also
  valid storage-key segments are accepted, so an extraction key can never leave its prefix;
* the central directory is size-capped and entry count is checked BEFORE it is read;
* sizes in the headers are only claims: while streaming, the real number of decompressed bytes is
  counted against the declared size, the per-file limit, the shared total budget and the
  compression ratio; any excess aborts immediately (``zlib`` output is produced in 64 KiB pieces
  so a single input chunk cannot expand without bound);
* the local header must agree with the central directory (name, method, encryption flag), entries
  may not overlap, and CRC32 is verified;
* encrypted entries, symlinks, devices/FIFOs, ZIP64, multi-disk archives and compression methods
  other than stored/deflate are rejected, not skipped.

No function here touches the database or authorization.
"""

import re
import stat
import struct
import zlib
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field

from app.core.config import Settings
from app.core.storage import ObjectStorage

EOCD_SIG = b"PK\x05\x06"
EOCD64_LOCATOR_SIG = b"PK\x06\x07"
CEN_SIG = b"PK\x01\x02"
LOC_SIG = b"PK\x03\x04"

_EOCD = struct.Struct("<4sHHHHIIH")  # 22 bytes
_CEN = struct.Struct("<4sHHHHHHIIIHHHHHII")  # 46 bytes
_LOC = struct.Struct("<4sHHHHHIIIHH")  # 30 bytes

MAX_COMMENT = 65535
PIECE = 64 * 1024  # decompression output piece
SLACK = 1024 * 1024  # ratio checks ignore the first MiB (tiny files compress extremely well)
MAX_ISSUES = 50

# segment rule is the storage-key rule (core.storage._SEGMENT), restated here so a change there
# is noticed by the tests rather than silently widening what archives may contain
_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_DRIVE = re.compile(r"^[A-Za-z]:")


class ZipRejected(Exception):
    """The archive as a whole cannot be processed (fatal, single reason)."""

    def __init__(self, code: str, message: str, path: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    path: str | None = None

    def as_dict(self) -> dict[str, str | None]:
        return {"code": self.code, "message": self.message, "path": self.path}


@dataclass(frozen=True)
class ZipLimits:
    max_entries: int = 2000
    max_file_bytes: int = 100 * 1024 * 1024
    max_total_bytes: int = 1024 * 1024 * 1024
    max_ratio: int = 100
    max_depth: int = 8
    max_path_chars: int = 240
    max_central_directory_bytes: int = 4 * 1024 * 1024
    max_manifest_bytes: int = 1024 * 1024
    max_video_bytes: int = 50 * 1024 * 1024  # a bundled video file (resource category "video")
    allow_http_links: bool = False  # package link resources must be https:// unless enabled

    @classmethod
    def from_settings(cls, settings: Settings) -> "ZipLimits":
        return cls(
            max_entries=settings.import_max_entries,
            max_file_bytes=settings.import_max_file_mb * 1024 * 1024,
            max_total_bytes=settings.import_max_total_mb * 1024 * 1024,
            max_ratio=settings.import_max_ratio,
            max_video_bytes=settings.import_max_video_mb * 1024 * 1024,
            allow_http_links=settings.import_allow_http_links,
        )


@dataclass(frozen=True)
class ZipEntry:
    path: str  # normalised, no trailing slash
    raw_name: bytes
    is_dir: bool
    method: int  # 0 stored, 8 deflate
    crc32: int
    compressed_size: int
    size: int
    local_offset: int


@dataclass
class ZipInspection:
    archive_size: int
    cd_offset: int
    entries: list[ZipEntry] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    total_uncompressed: int = 0
    truncated: bool = False

    @property
    def files(self) -> list[ZipEntry]:
        return [e for e in self.entries if not e.is_dir]


@dataclass
class ExtractionBudget:
    """Shared across every entry of one extraction run."""

    max_total: int
    total: int = 0


class EntryRejected(Exception):
    """A single entry failed while streaming (size/ratio/CRC/budget/header problems)."""

    def __init__(self, code: str, message: str, path: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path


# ----------------------------------------------------------------------------- paths
def display(raw: str) -> str:
    """Printable, truncated form of an untrusted name for messages and reports."""
    return _CONTROL.sub("?", raw)[:120]


def normalize_entry_path(raw: str, *, is_dir: bool, limits: ZipLimits) -> str:
    """Validated relative path with ``/`` separators and no trailing slash.

    Raises ``ValueError(code)`` with a stable code. Rejected: empty names, NUL/control characters,
    backslashes, absolute paths, Windows drive and UNC paths, ``.``/``..`` segments, empty
    segments, over-deep or over-long paths, and any segment that is not a valid storage-key
    segment (letters, digits, ``.``, ``_``, ``-``; must start with a letter or digit).
    """
    if not raw:
        raise ValueError("ENTRY_NAME_EMPTY")
    if _CONTROL.search(raw):
        raise ValueError("ENTRY_NAME_CONTROL_CHARS")
    if "\\" in raw:
        raise ValueError("ENTRY_NAME_BACKSLASH")
    if raw.startswith("/") or _DRIVE.match(raw):
        raise ValueError("ENTRY_PATH_ABSOLUTE")
    name = raw[:-1] if raw.endswith("/") else raw
    if is_dir != raw.endswith("/"):
        raise ValueError("ENTRY_NAME_INVALID")
    if not name:
        raise ValueError("ENTRY_NAME_EMPTY")
    if len(name) > limits.max_path_chars:
        raise ValueError("ENTRY_PATH_TOO_LONG")
    segments = name.split("/")
    if len(segments) > limits.max_depth:
        raise ValueError("ENTRY_PATH_TOO_DEEP")
    for segment in segments:
        if segment in ("", ".", ".."):
            raise ValueError("ENTRY_PATH_TRAVERSAL")
        if not _SEGMENT.match(segment):
            raise ValueError("ENTRY_NAME_INVALID")
    return name


_PATH_MESSAGES = {
    "ENTRY_NAME_EMPTY": "An entry has an empty name.",
    "ENTRY_NAME_CONTROL_CHARS": "An entry name contains control characters.",
    "ENTRY_NAME_BACKSLASH": "Entry names must use '/' separators, not backslashes.",
    "ENTRY_PATH_ABSOLUTE": "Absolute and drive paths are not allowed.",
    "ENTRY_PATH_TOO_LONG": "An entry path is too long.",
    "ENTRY_PATH_TOO_DEEP": "An entry path is nested too deeply.",
    "ENTRY_PATH_TRAVERSAL": "Paths containing '.', '..' or empty segments are not allowed.",
    "ENTRY_NAME_INVALID": (
        "Use only letters, digits, '.', '_' and '-' in file and folder names "
        "(each name must start with a letter or digit)."
    ),
}


def path_message(code: str) -> str:
    return _PATH_MESSAGES.get(code, "The entry name is not allowed.")


# ----------------------------------------------------------------------------- reading
async def read_range(storage: ObjectStorage, key: str, start: int, length: int) -> bytes:
    if length <= 0:
        return b""
    out = bytearray()
    async for block in storage.iter_range(key, start, start + length - 1):
        out += block
    return bytes(out)


def _decode_name(raw: bytes, flags: int) -> str:
    return raw.decode("utf-8", "replace") if flags & 0x800 else raw.decode("cp437")


async def inspect_archive(
    storage: ObjectStorage, key: str, archive_size: int, limits: ZipLimits
) -> ZipInspection:
    """Parse the central directory and validate every entry WITHOUT reading any file data.

    Fatal structure problems raise ``ZipRejected``; per-entry problems are collected as ``Issue``
    objects (capped at ``MAX_ISSUES``) so a package author sees them all at once.
    """
    if archive_size < _EOCD.size:
        raise ZipRejected("ZIP_TOO_SMALL", "The file is too small to be a ZIP archive.")
    tail_len = min(archive_size, MAX_COMMENT + _EOCD.size + 20)
    tail_start = archive_size - tail_len
    tail = await read_range(storage, key, tail_start, tail_len)
    pos = tail.rfind(EOCD_SIG)
    if pos < 0 or len(tail) - pos < _EOCD.size:
        raise ZipRejected("ZIP_MALFORMED", "The ZIP end-of-archive record was not found.")
    (_, disk, cd_disk, n_this, n_total, cd_size, cd_offset, comment_len) = _EOCD.unpack_from(
        tail, pos
    )
    if pos >= 20 and tail[pos - 20 : pos - 16] == EOCD64_LOCATOR_SIG:
        raise ZipRejected("ZIP64_UNSUPPORTED", "ZIP64 archives are not supported.")
    if 0xFFFF in (n_this, n_total) or 0xFFFFFFFF in (cd_size, cd_offset):
        raise ZipRejected("ZIP64_UNSUPPORTED", "ZIP64 archives are not supported.")
    if disk != 0 or cd_disk != 0 or n_this != n_total:
        raise ZipRejected("ZIP_MULTIDISK", "Multi-part archives are not supported.")
    if pos + _EOCD.size + comment_len != len(tail):
        raise ZipRejected("ZIP_MALFORMED", "The ZIP archive has unexpected trailing data.")
    if n_total == 0:
        raise ZipRejected("ZIP_EMPTY", "The ZIP archive contains no entries.")
    if n_total > limits.max_entries:
        raise ZipRejected(
            "TOO_MANY_ENTRIES",
            f"The archive has {n_total} entries; the limit is {limits.max_entries}.",
        )
    eocd_abs = tail_start + pos
    if (
        cd_size > limits.max_central_directory_bytes
        or cd_size < _CEN.size * n_total
        or cd_offset + cd_size > eocd_abs
    ):
        raise ZipRejected("ZIP_MALFORMED", "The ZIP central directory is invalid.")

    cd = await read_range(storage, key, cd_offset, cd_size)
    if len(cd) != cd_size:
        raise ZipRejected("ZIP_MALFORMED", "The ZIP central directory is truncated.")

    result = ZipInspection(archive_size=archive_size, cd_offset=cd_offset)

    def issue(code: str, message: str, path: str | None = None) -> None:
        if len(result.issues) >= MAX_ISSUES:
            result.truncated = True
        else:
            result.issues.append(Issue(code, message, path))

    seen: dict[str, str] = {}
    offset = 0
    for _ in range(n_total):
        if offset + _CEN.size > len(cd):
            raise ZipRejected("ZIP_MALFORMED", "The ZIP central directory is truncated.")
        (
            sig,
            made_by,
            _needed,
            flags,
            method,
            _time,
            _date,
            crc,
            comp_size,
            size,
            name_len,
            extra_len,
            comment_n,
            disk_start,
            _int_attr,
            ext_attr,
            local_offset,
        ) = _CEN.unpack_from(cd, offset)
        if sig != CEN_SIG:
            raise ZipRejected("ZIP_MALFORMED", "The ZIP central directory is corrupt.")
        end = offset + _CEN.size + name_len + extra_len + comment_n
        if end > len(cd) or name_len == 0:
            raise ZipRejected("ZIP_MALFORMED", "The ZIP central directory is corrupt.")
        raw_name = cd[offset + _CEN.size : offset + _CEN.size + name_len]
        offset = end
        name = _decode_name(raw_name, flags)
        label = display(name)

        if 0xFFFFFFFF in (comp_size, size, local_offset):
            raise ZipRejected("ZIP64_UNSUPPORTED", "ZIP64 archives are not supported.")
        is_dir = name.endswith("/")
        try:
            path = normalize_entry_path(name, is_dir=is_dir, limits=limits)
        except ValueError as exc:
            code = str(exc)
            issue(code, path_message(code), label)
            continue

        problem = _entry_problem(
            flags, method, made_by, ext_attr, disk_start, is_dir, comp_size, size, crc
        )
        if problem is not None:
            issue(problem[0], problem[1], label)
            continue
        if local_offset + _LOC.size > cd_offset:
            issue("ZIP_MALFORMED", "An entry points outside the archive.", label)
            continue
        if size > limits.max_file_bytes:
            issue(
                "ENTRY_TOO_LARGE",
                f"The file is larger than the {limits.max_file_bytes // (1024 * 1024)} MB limit.",
                label,
            )
            continue
        if size > limits.max_ratio * comp_size + SLACK:
            issue("COMPRESSION_RATIO_EXCEEDED", "The file compresses suspiciously well.", label)
            continue
        folded = path.casefold()
        if folded in seen:
            issue("DUPLICATE_PATH", "Two entries have the same path.", label)
            continue
        seen[folded] = path
        result.total_uncompressed += size
        result.entries.append(
            ZipEntry(path, raw_name, is_dir, method, crc, comp_size, size, local_offset)
        )

    if offset != len(cd):
        raise ZipRejected("ZIP_MALFORMED", "The ZIP central directory has unexpected data.")

    if result.total_uncompressed > limits.max_total_bytes:
        raise ZipRejected(
            "TOTAL_TOO_LARGE",
            "The package expands to more than "
            f"{limits.max_total_bytes // (1024 * 1024)} MB uncompressed.",
        )
    if result.total_uncompressed > limits.max_ratio * archive_size + SLACK:
        raise ZipRejected("COMPRESSION_RATIO_EXCEEDED", "The package compresses suspiciously well.")
    _structure_issues(result, issue)
    return result


def _entry_problem(
    flags: int,
    method: int,
    made_by: int,
    ext_attr: int,
    disk_start: int,
    is_dir: bool,
    comp_size: int,
    size: int,
    crc: int,
) -> tuple[str, str] | None:
    if flags & 0x1 or flags & 0x40:
        return "ENTRY_ENCRYPTED", "Encrypted entries are not supported."
    if disk_start != 0:
        return "ZIP_MULTIDISK", "Multi-part archives are not supported."
    if method not in (0, 8):
        return "ENTRY_METHOD_UNSUPPORTED", "Only stored and deflate compression are supported."
    if (made_by >> 8) == 3:  # created on Unix: the mode is in the high 16 bits
        file_type = stat.S_IFMT(ext_attr >> 16)
        if file_type == stat.S_IFLNK:
            return "ENTRY_SYMLINK", "Symbolic links are not allowed."
        if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
            return "ENTRY_SPECIAL_FILE", "Special files (devices, pipes, sockets) are not allowed."
        if file_type == stat.S_IFDIR and not is_dir:
            return "ENTRY_NAME_INVALID", "A directory entry is missing its trailing slash."
        if file_type == stat.S_IFREG and is_dir:
            return "ENTRY_NAME_INVALID", "A file entry has a trailing slash."
    if is_dir:
        if size or comp_size:
            return "ZIP_MALFORMED", "A directory entry has data."
        return None
    if method == 0 and comp_size != size:
        return "ZIP_MALFORMED", "A stored entry has inconsistent sizes."
    if method == 8 and size > 0 and comp_size == 0:
        return "ZIP_MALFORMED", "A compressed entry has no data."
    if size == 0 and crc != 0:
        return "ZIP_MALFORMED", "An empty entry has a checksum."
    return None


def _structure_issues(result: ZipInspection, add: Callable[[str, str, str | None], None]) -> None:
    files = {e.path.casefold(): e for e in result.entries if not e.is_dir}
    dirs = {e.path.casefold() for e in result.entries if e.is_dir}
    for folded, entry in files.items():
        if folded in dirs:
            add("PATH_CONFLICT", "A path is both a file and a folder.", entry.path)
            continue
        parts = folded.split("/")
        for i in range(1, len(parts)):
            if "/".join(parts[:i]) in files:
                add("PATH_CONFLICT", "A file is used as a folder.", entry.path)
                break
    # entries must not overlap (a classic way to make a tiny archive expand enormously)
    ordered = sorted((e for e in result.entries if not e.is_dir), key=lambda e: e.local_offset)
    for current, following in zip(ordered, ordered[1:], strict=False):
        end = current.local_offset + _LOC.size + len(current.raw_name) + current.compressed_size
        if end > following.local_offset:
            add("OVERLAPPING_ENTRIES", "Entries overlap inside the archive.", current.path)
            break


# ----------------------------------------------------------------------------- streaming
async def stream_entry(
    storage: ObjectStorage,
    key: str,
    inspection: ZipInspection,
    entry: ZipEntry,
    limits: ZipLimits,
    budget: ExtractionBudget,
) -> AsyncIterator[bytes]:
    """Yield the decompressed bytes of one file entry, enforcing every limit on the REAL stream.

    Raises ``EntryRejected`` on any violation (the consumer, ``put_stream``, then discards its
    temporary file). Directory entries yield nothing.
    """
    if entry.is_dir:
        return
    header = await read_range(storage, key, entry.local_offset, _LOC.size)
    if len(header) != _LOC.size:
        raise EntryRejected("ZIP_MALFORMED", "An entry header is truncated.", entry.path)
    (sig, _v, flags, method, _t, _d, _crc, _cs, _us, name_len, extra_len) = _LOC.unpack(header)
    if sig != LOC_SIG:
        raise EntryRejected("ZIP_MALFORMED", "An entry header is corrupt.", entry.path)
    if flags & 0x1 or flags & 0x40:
        raise EntryRejected("ENTRY_ENCRYPTED", "Encrypted entries are not supported.", entry.path)
    if method != entry.method:
        raise EntryRejected(
            "ZIP_MALFORMED", "An entry header disagrees with the index.", entry.path
        )
    local_name = await read_range(storage, key, entry.local_offset + _LOC.size, name_len)
    if local_name != entry.raw_name:
        raise EntryRejected(
            "ZIP_MALFORMED", "An entry header disagrees with the index.", entry.path
        )
    data_start = entry.local_offset + _LOC.size + name_len + extra_len
    data_end = data_start + entry.compressed_size
    if data_end > inspection.cd_offset:
        raise EntryRejected("ZIP_MALFORMED", "An entry runs past the archive data.", entry.path)

    produced = 0
    consumed = 0
    crc = 0
    inflater = zlib.decompressobj(-15) if entry.method == 8 else None

    def account(piece: bytes) -> None:
        nonlocal produced, crc
        produced += len(piece)
        budget.total += len(piece)
        if produced > entry.size:
            raise EntryRejected(
                "ENTRY_SIZE_MISMATCH", "A file is larger than its declared size.", entry.path
            )
        if produced > limits.max_file_bytes:
            raise EntryRejected("ENTRY_TOO_LARGE", "A file exceeds the size limit.", entry.path)
        if budget.total > budget.max_total:
            raise EntryRejected("TOTAL_TOO_LARGE", "The package expands too much.", entry.path)
        if produced > limits.max_ratio * consumed + SLACK:
            raise EntryRejected(
                "COMPRESSION_RATIO_EXCEEDED", "A file compresses suspiciously well.", entry.path
            )
        crc = zlib.crc32(piece, crc)

    if entry.compressed_size > 0:
        async for raw in storage.iter_range(key, data_start, data_end - 1):
            consumed += len(raw)
            if inflater is None:
                account(raw)
                yield raw
                continue
            data = raw
            while data:
                piece = inflater.decompress(data, PIECE)
                data = inflater.unconsumed_tail
                if piece:
                    account(piece)
                    yield piece
                elif data:
                    raise EntryRejected(
                        "ZIP_MALFORMED", "A compressed entry is corrupt.", entry.path
                    )
                if inflater.eof:
                    break
            if inflater.eof and inflater.unused_data:
                raise EntryRejected(
                    "ZIP_MALFORMED", "A compressed entry has extra data.", entry.path
                )
    if consumed != entry.compressed_size:
        raise EntryRejected("ZIP_MALFORMED", "An entry is truncated.", entry.path)
    if inflater is not None and entry.size > 0 and not inflater.eof:
        raise EntryRejected("ZIP_MALFORMED", "A compressed entry is truncated.", entry.path)
    if produced != entry.size:
        raise EntryRejected(
            "ENTRY_SIZE_MISMATCH", "A file does not match its declared size.", entry.path
        )
    if crc != entry.crc32:
        raise EntryRejected("ENTRY_CRC_MISMATCH", "A file failed its checksum.", entry.path)


async def read_entry_bytes(
    storage: ObjectStorage,
    key: str,
    inspection: ZipInspection,
    entry: ZipEntry,
    limits: ZipLimits,
    *,
    max_bytes: int,
) -> bytes:
    """Whole (small) entry in memory, for the manifest; refuses anything over ``max_bytes``."""
    if entry.size > max_bytes:
        raise EntryRejected("ENTRY_TOO_LARGE", "The file is too large.", entry.path)
    budget = ExtractionBudget(max_total=max_bytes)
    out = bytearray()
    async for piece in stream_entry(storage, key, inspection, entry, limits, budget):
        out += piece
    return bytes(out)

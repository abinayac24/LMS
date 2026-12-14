"""Stage 1 + 2: backup archive inspection and secure extraction.

Rules (each violation is a refusal of the whole backup unless stated otherwise):

* format by magic bytes: gzip (tar inside, the current Moodle format) or zip (legacy); nothing else;
* compressed size, member count, expanded total and expanded/compressed ratio are capped; the gzip
  stream itself is read through a byte budget, so long-name/PAX headers cannot inflate memory either;
* only regular files and directories; symlinks, hard links, devices, FIFOs and sparse files refused;
* names: relative, ``/``-separated, no ``.``/``..``/empty segments, no control characters or
  backslashes, no drive letters, conservative character set, no Windows device names, length and
  depth caps; exact and case-insensitive duplicates and file/directory clashes refused;
* nothing is extracted by name into a caller-chosen place: every file is written by this module to a
  path it built from validated segments, opened exclusively (O_EXCL), and checked to stay under the
  work directory; byte counts must equal the declared size;
* nested archives are never opened (their first bytes are recorded so later stages can report them);
* oversized ``files/`` blobs are skipped (reported as missing media later), not extracted.
"""

import gzip
import os
import re
import tarfile
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO

from .errors import ConversionRefused
from .limits import Limits

_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,254}$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_DRIVE = re.compile(r"^[A-Za-z]:")
_WINDOWS_DEVICES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
# Moodle writes this index at the archive root; it is the only dot-name accepted (and ignored).
ARCHIVE_INDEX = ".ARCHIVE_INDEX"
HEAD_BYTES = 512  # enough for the tar "ustar" marker at offset 257
_COPY_CHUNK = 64 * 1024


@dataclass
class Extracted:
    root: Path
    archive_format: str  # "tar.gz" | "zip"
    compressed_size: int
    files: dict[str, Path] = field(default_factory=dict)  # validated relative name -> disk path
    sizes: dict[str, int] = field(default_factory=dict)
    heads: dict[str, bytes] = field(default_factory=dict)  # first bytes of every file
    oversized: dict[str, int] = field(default_factory=dict)  # name -> declared size (not extracted)
    directories: set[str] = field(default_factory=set)
    entry_count: int = 0
    total_bytes: int = 0

    def read_bytes(self, name: str) -> bytes:
        return self.files[name].read_bytes()


def detect_format(path: Path) -> str:
    with path.open("rb") as handle:
        head = handle.read(4)
    if head[:2] == b"\x1f\x8b":
        return "tar.gz"
    if head in (b"PK\x03\x04", b"PK\x05\x06"):
        return "zip"
    raise ConversionRefused(
        "UNSUPPORTED_ARCHIVE", "The file is neither a gzip-compressed tar (.mbz) nor a zip archive."
    )


def normalize_member_name(raw: str, limits: Limits) -> str:
    """Validated relative name without trailing slash ("" for the archive root itself)."""
    if not isinstance(raw, str) or _CONTROL.search(raw):
        raise ConversionRefused("UNSAFE_PATH", "An archive entry name contains control characters.")
    if "\\" in raw:
        raise ConversionRefused("UNSAFE_PATH", "An archive entry name contains a backslash.", _shown(raw))
    if raw.startswith("/") or _DRIVE.match(raw):
        raise ConversionRefused("PATH_ABSOLUTE", "An archive entry has an absolute path.", _shown(raw))
    name = raw
    while name.startswith("./"):
        name = name[2:]
    name = name.rstrip("/")
    if name in ("", "."):
        return ""
    if len(name) > limits.max_path_chars:
        raise ConversionRefused("PATH_TOO_LONG", "An archive entry path is too long.", _shown(raw))
    segments = name.split("/")
    if len(segments) > limits.max_path_depth:
        raise ConversionRefused("PATH_TOO_DEEP", "An archive entry is nested too deeply.", _shown(raw))
    for index, segment in enumerate(segments):
        if segment in ("", ".", ".."):
            raise ConversionRefused(
                "PATH_TRAVERSAL", "Archive paths must not contain '.', '..' or empty segments.", _shown(raw)
            )
        if segment == ARCHIVE_INDEX and index == 0 and len(segments) == 1:
            continue
        if not _SEGMENT.match(segment):
            raise ConversionRefused("UNSAFE_FILENAME", "An archive entry name is not allowed.", _shown(raw))
        if segment.endswith("."):
            # Windows silently strips trailing dots, so "a." and "a" would alias each other
            raise ConversionRefused("UNSAFE_FILENAME", "An archive entry name ends with a dot.", _shown(raw))
        if segment.split(".", 1)[0].upper() in _WINDOWS_DEVICES:
            raise ConversionRefused("UNSAFE_FILENAME", "An archive entry uses a reserved device name.", _shown(raw))
    return name


def _shown(raw: str) -> str:
    return _CONTROL.sub("?", raw)[:160]


class _BoundedReader:
    """Read-only wrapper that refuses once more than ``limit`` bytes have been produced."""

    def __init__(self, inner: BinaryIO, limit: int) -> None:
        self._inner = inner
        self._limit = limit
        self.produced = 0

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = _COPY_CHUNK
        data = self._inner.read(size)
        self.produced += len(data)
        if self.produced > self._limit:
            raise ConversionRefused(
                "ARCHIVE_EXPANDS_TOO_MUCH", "The backup expands beyond the configured limit."
            )
        return data


class _Collector:
    def __init__(self, extracted: Extracted, limits: Limits) -> None:
        self.x = extracted
        self.limits = limits
        self._casefold: set[str] = set()  # casefolded file names
        self._implied_dirs: set[str] = set()  # casefolded parents of files
        self._dirs: set[str] = set()  # casefolded explicit directory entries

    def _count(self) -> None:
        self.x.entry_count += 1
        if self.x.entry_count > self.limits.max_entries:
            raise ConversionRefused("TOO_MANY_ENTRIES", f"The backup has more than {self.limits.max_entries} entries.")

    def add_dir(self, name: str) -> None:
        self._count()
        if not name:
            return
        folded = name.casefold()
        if folded in self._casefold:
            raise ConversionRefused("PATH_CONFLICT", "A directory clashes with a file of the same name.", name)
        self._dirs.add(folded)
        self.x.directories.add(name)

    def plan_file(self, name: str, size: int) -> bool:
        """Account for a regular file; True when it should be extracted."""
        self._count()
        if not name:
            raise ConversionRefused("UNSAFE_PATH", "A file entry has an empty name.")
        folded = name.casefold()
        if folded in self._casefold:
            raise ConversionRefused("DUPLICATE_ENTRY", "The backup contains the same path twice.", name)
        if folded in self._implied_dirs or folded in self._dirs:
            raise ConversionRefused("PATH_CONFLICT", "A file clashes with a directory of the same name.", name)
        parts = folded.split("/")
        for depth in range(1, len(parts)):
            parent = "/".join(parts[:depth])
            if parent in self._casefold:
                raise ConversionRefused("PATH_CONFLICT", "A path uses a file as a directory.", name)
            self._implied_dirs.add(parent)
        self._casefold.add(folded)
        if size < 0:
            raise ConversionRefused("ARCHIVE_CORRUPT", "An entry declares a negative size.", name)
        self.x.total_bytes += size
        if self.x.total_bytes > self.limits.max_total_bytes:
            raise ConversionRefused("ARCHIVE_EXPANDS_TOO_MUCH", "The backup expands beyond the configured limit.")
        if self.x.total_bytes > self.limits.max_ratio * self.x.compressed_size + self.limits.ratio_slack:
            raise ConversionRefused(
                "COMPRESSION_RATIO", "The backup's compression ratio is suspicious (possible archive bomb)."
            )
        if name == ARCHIVE_INDEX:
            return False
        if size > self.limits.max_entry_bytes:
            if name.startswith("files/"):
                self.x.oversized[name] = size
                return False
            raise ConversionRefused("ENTRY_TOO_LARGE", "An archive entry is larger than the limit.", name)
        if name.lower().endswith(".xml") and size > self.limits.max_xml_bytes:
            raise ConversionRefused("XML_TOO_LARGE", "An XML file in the backup is larger than the limit.", name)
        return True

    def write(self, name: str, stream: BinaryIO, size: int) -> None:
        root = self.x.root
        target = root.joinpath(*name.split("/"))
        resolved_root = root.resolve()
        if resolved_root not in target.resolve().parents:
            raise ConversionRefused("PATH_TRAVERSAL", "An entry would be written outside the work folder.", name)
        target.parent.mkdir(parents=True, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        try:
            fd = os.open(target, flags, 0o600)
        except FileExistsError as exc:
            raise ConversionRefused("DUPLICATE_ENTRY", "The backup contains the same path twice.", name) from exc
        produced = 0
        head = bytearray()
        with os.fdopen(fd, "wb") as out:
            while True:
                chunk = stream.read(min(_COPY_CHUNK, size - produced + 1))
                if not chunk:
                    break
                produced += len(chunk)
                if produced > size:
                    raise ConversionRefused("SIZE_MISMATCH", "An entry is larger than it declares.", name)
                if len(head) < HEAD_BYTES:
                    head += chunk[: HEAD_BYTES - len(head)]
                out.write(chunk)
        if produced != size:
            raise ConversionRefused("SIZE_MISMATCH", "An entry is shorter than it declares.", name)
        self.x.files[name] = target
        self.x.sizes[name] = size
        self.x.heads[name] = bytes(head)


def extract(path: Path, work: Path, limits: Limits) -> Extracted:
    """Inspect and extract ``path`` into the empty directory ``work``."""
    if not path.is_file():
        raise ConversionRefused("BACKUP_NOT_FOUND", "The backup file does not exist.", str(path.name))
    compressed = path.stat().st_size
    if compressed == 0:
        raise ConversionRefused("ARCHIVE_CORRUPT", "The backup file is empty.")
    if compressed > limits.max_archive_bytes:
        raise ConversionRefused("ARCHIVE_TOO_LARGE", "The backup file is larger than the configured limit.")
    fmt = detect_format(path)
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise ConversionRefused("WORK_DIR_NOT_EMPTY", "The extraction folder must be empty.")
    extracted = Extracted(root=work, archive_format=fmt, compressed_size=compressed)
    collector = _Collector(extracted, limits)
    try:
        if fmt == "tar.gz":
            _extract_tar_gz(path, collector, limits)
        else:
            _extract_zip(path, collector, limits)
    except ConversionRefused:
        raise
    except (tarfile.TarError, zipfile.BadZipFile, gzip.BadGzipFile, zlib.error, EOFError, OSError, ValueError) as exc:
        raise ConversionRefused("ARCHIVE_CORRUPT", f"The backup cannot be read ({type(exc).__name__}).") from exc
    return extracted


def _extract_tar_gz(path: Path, collector: _Collector, limits: Limits) -> None:
    budget = limits.max_total_bytes + limits.max_entries * 4096 + 16 * 1024 * 1024
    with path.open("rb") as raw, gzip.GzipFile(fileobj=raw, mode="rb") as gz:
        bounded = _BoundedReader(gz, budget)
        with tarfile.open(fileobj=bounded, mode="r|") as archive:  # type: ignore[call-overload]
            for member in archive:
                name = normalize_member_name(member.name, limits)
                if member.issym():
                    raise ConversionRefused("SYMLINK_FORBIDDEN", "The backup contains a symbolic link.", name)
                if member.islnk():
                    raise ConversionRefused("HARDLINK_FORBIDDEN", "The backup contains a hard link.", name)
                if member.isdir():
                    collector.add_dir(name)
                    continue
                if not member.isreg() or member.issparse():
                    raise ConversionRefused(
                        "ENTRY_TYPE_FORBIDDEN", "The backup contains a special file (device, FIFO or sparse).", name
                    )
                if collector.plan_file(name, member.size):
                    stream = archive.extractfile(member)
                    if stream is None:
                        raise ConversionRefused("ARCHIVE_CORRUPT", "A file entry cannot be read.", name)
                    collector.write(name, stream, member.size)


def _extract_zip(path: Path, collector: _Collector, limits: Limits) -> None:
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > limits.max_entries:
            raise ConversionRefused("TOO_MANY_ENTRIES", f"The backup has more than {limits.max_entries} entries.")
        raw_names: set[str] = set()
        for info in infos:
            if info.filename in raw_names:
                raise ConversionRefused("DUPLICATE_ENTRY", "The backup contains the same path twice.", _shown(info.filename))
            raw_names.add(info.filename)
        for info in infos:
            name = normalize_member_name(info.filename, limits)
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ConversionRefused("SYMLINK_FORBIDDEN", "The backup contains a symbolic link.", name)
            if mode not in (0, 0o100000, 0o040000):
                raise ConversionRefused("ENTRY_TYPE_FORBIDDEN", "The backup contains a special file.", name)
            if info.flag_bits & 0x1:
                raise ConversionRefused("ENCRYPTED_ENTRY", "Encrypted archive entries are not accepted.", name)
            if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise ConversionRefused("UNSUPPORTED_COMPRESSION", "Only stored or deflated entries are accepted.", name)
            if info.is_dir():
                collector.add_dir(name)
                continue
            if info.file_size > limits.max_ratio * max(info.compress_size, 1) + limits.ratio_slack:
                raise ConversionRefused(
                    "COMPRESSION_RATIO", "An entry's compression ratio is suspicious (possible archive bomb).", name
                )
            if collector.plan_file(name, info.file_size):
                with archive.open(info) as stream:
                    collector.write(name, stream, info.file_size)

"""Allowed learning-resource file types, magic-byte validation and filename hygiene.

The served ``Content-Type`` always comes from this table, never from the client, and the first
bytes of every upload must match the declared extension. SVG, HTML, scripts and archives are not
allowed at all (they can execute in a browser origin or hide content).
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from app.core.config import Settings


def _starts(prefix: bytes) -> Callable[[bytes], bool]:
    return lambda head: head.startswith(prefix)


_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _riff_webp(head: bytes) -> bool:
    return head[:4] == b"RIFF" and head[8:12] == b"WEBP"


def _mp4(head: bytes) -> bool:
    return head[4:8] == b"ftyp"


def _text(head: bytes) -> bool:
    if b"\x00" in head:
        return False
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as exc:
        # a multi-byte character cut by the sniff window is fine
        if exc.start < len(head) - 4:
            return False
    return True


@dataclass(frozen=True)
class FileType:
    extension: str
    category: str  # document | video | image | other
    content_type: str
    inline: bool  # may be displayed by the browser; everything else is download-only
    matches: Callable[[bytes], bool]


_TYPES = (
    FileType("pdf", "document", "application/pdf", True, _starts(b"%PDF-")),
    FileType("doc", "document", "application/msword", False, _starts(_OLE)),
    FileType(
        "docx",
        "document",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        False,
        _starts(b"PK\x03\x04"),
    ),
    FileType("ppt", "document", "application/vnd.ms-powerpoint", False, _starts(_OLE)),
    FileType(
        "pptx",
        "document",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        False,
        _starts(b"PK\x03\x04"),
    ),
    FileType("xls", "document", "application/vnd.ms-excel", False, _starts(_OLE)),
    FileType(
        "xlsx",
        "document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        False,
        _starts(b"PK\x03\x04"),
    ),
    FileType("txt", "other", "text/plain; charset=utf-8", False, _text),
    FileType("csv", "other", "text/csv; charset=utf-8", False, _text),
    FileType("png", "image", "image/png", True, _starts(b"\x89PNG\r\n\x1a\n")),
    FileType("jpg", "image", "image/jpeg", True, _starts(b"\xff\xd8\xff")),
    FileType("jpeg", "image", "image/jpeg", True, _starts(b"\xff\xd8\xff")),
    FileType("gif", "image", "image/gif", True, lambda h: h.startswith((b"GIF87a", b"GIF89a"))),
    FileType("webp", "image", "image/webp", True, _riff_webp),
    FileType("mp4", "video", "video/mp4", True, _mp4),
    FileType("webm", "video", "video/webm", True, _starts(b"\x1a\x45\xdf\xa3")),
)
BY_EXTENSION = {t.extension: t for t in _TYPES}
ALLOWED_EXTENSIONS = tuple(sorted(BY_EXTENSION))
SNIFF_BYTES = 4096

_CONTROL = re.compile(r"[\x00-\x1f\x7f\"\\/:*?<>|]")


def clean_filename(raw: str) -> tuple[str, str]:
    """(display name, lower-case extension). Path parts and control characters are dropped; the
    name is only ever displayed and used in Content-Disposition, never as a storage path."""
    name = raw.replace("\\", "/").rsplit("/", 1)[-1]
    name = _CONTROL.sub("_", name).strip(" .")
    if not name or "." not in name:
        raise ValueError("The file needs a name with an extension")
    name = name[-200:]
    extension = name.rsplit(".", 1)[-1].lower()
    return name, extension


def file_type_for(extension: str) -> FileType:
    found = BY_EXTENSION.get(extension)
    if found is None:
        raise ValueError(
            f"Files of type .{extension} are not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    return found


def max_bytes(settings: Settings, category: str) -> int:
    megabytes = settings.lms_max_video_mb if category == "video" else settings.lms_max_document_mb
    return megabytes * 1024 * 1024


def content_disposition(name: str, *, inline: bool) -> str:
    """RFC 6266 header with an ASCII fallback and a UTF-8 ``filename*``."""
    from urllib.parse import quote

    ascii_name = name.encode("ascii", "replace").decode().replace("?", "_")
    return (
        f"{'inline' if inline else 'attachment'}; "
        f"filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}"
    )

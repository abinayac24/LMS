"""File-type policy (a copy of the importer's allow-list, so the converter never imports backend code)
and URL hygiene (credential scrubbing, tracking-parameter removal, video host recognition).

The allow-list is deliberately NOT extended: source-code types (.c, .h, .py, .java) need decision D3.
Embedded players are NOT produced: decision D4. Videos become ordinary https link resources.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _starts(prefix: bytes) -> Callable[[bytes], bool]:
    return lambda head: head.startswith(prefix)


def _text(head: bytes) -> bool:
    if b"\x00" in head:
        return False
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as exc:
        if exc.start < len(head) - 4:  # a multi-byte character cut by the sniff window is fine
            return False
    return True


@dataclass(frozen=True)
class FileType:
    extension: str
    category: str  # document | video | image | other  (same categories as the importer)
    media_type: str
    matches: Callable[[bytes], bool]


_TYPES = (
    FileType("pdf", "document", "application/pdf", _starts(b"%PDF-")),
    FileType("doc", "document", "application/msword", _starts(_OLE)),
    FileType("docx", "document", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", _starts(b"PK\x03\x04")),
    FileType("ppt", "document", "application/vnd.ms-powerpoint", _starts(_OLE)),
    FileType("pptx", "document", "application/vnd.openxmlformats-officedocument.presentationml.presentation", _starts(b"PK\x03\x04")),
    FileType("xls", "document", "application/vnd.ms-excel", _starts(_OLE)),
    FileType("xlsx", "document", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", _starts(b"PK\x03\x04")),
    FileType("txt", "other", "text/plain; charset=utf-8", _text),
    FileType("csv", "other", "text/csv; charset=utf-8", _text),
    FileType("png", "image", "image/png", _starts(b"\x89PNG\r\n\x1a\n")),
    FileType("jpg", "image", "image/jpeg", _starts(b"\xff\xd8\xff")),
    FileType("jpeg", "image", "image/jpeg", _starts(b"\xff\xd8\xff")),
    FileType("gif", "image", "image/gif", lambda h: h.startswith((b"GIF87a", b"GIF89a"))),
    FileType("webp", "image", "image/webp", lambda h: h[:4] == b"RIFF" and h[8:12] == b"WEBP"),
    FileType("mp4", "video", "video/mp4", lambda h: h[4:8] == b"ftyp"),
    FileType("webm", "video", "video/webm", _starts(b"\x1a\x45\xdf\xa3")),
)
BY_EXTENSION = {t.extension: t for t in _TYPES}
IMAGE_EXTENSIONS = frozenset(t.extension for t in _TYPES if t.category == "image")
ARCHIVE_EXTENSIONS = frozenset(
    {"zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz", "mbz", "imscc", "jar", "war", "apk", "cab", "iso"}
)
_OFFICE_ZIP = frozenset({"docx", "pptx", "xlsx"})


def extension_of(filename: str) -> str:
    base = filename.rsplit("/", 1)[-1]
    return base.rsplit(".", 1)[-1].lower() if "." in base else ""


def looks_like_archive(head: bytes) -> bool:
    return (
        head.startswith((b"PK\x03\x04", b"\x1f\x8b", b"Rar!\x1a\x07", b"7z\xbc\xaf\x27\x1c", b"BZh", b"\xfd7zXZ\x00", b"MSCF"))
        or head[257:262] == b"ustar"
    )


def classify(filename: str, head: bytes) -> tuple[FileType | None, str | None]:
    """(file type, problem code). Problem codes: NESTED_ARCHIVE, FILE_TYPE_NOT_ALLOWED, MEDIA_TYPE_MISMATCH."""
    ext = extension_of(filename)
    if ext in ARCHIVE_EXTENSIONS:
        return None, "NESTED_ARCHIVE"
    file_type = BY_EXTENSION.get(ext)
    if file_type is None:
        return None, "NESTED_ARCHIVE" if looks_like_archive(head) else "FILE_TYPE_NOT_ALLOWED"
    if not file_type.matches(head):
        return None, "MEDIA_TYPE_MISMATCH"
    if ext not in _OFFICE_ZIP and looks_like_archive(head):
        return None, "NESTED_ARCHIVE"
    return file_type, None


# ----------------------------------------------------------------------------- URLs
_CREDENTIAL_PARAMS = frozenset(
    {"token", "wstoken", "sesskey", "key", "apikey", "api_key", "signature", "sig", "access_token",
     "auth", "password", "pwd", "pass", "secret", "x-amz-signature", "x-amz-credential", "x-amz-security-token"}
)  # fmt: skip
_TRACKING = re.compile(r"^(utm_[a-z]+|fbclid|gclid|mc_cid|mc_eid)$", re.IGNORECASE)
_WS = re.compile(r"[\x00-\x20\x7f]")
_YOUTUBE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_VIMEO_ID = re.compile(r"^\d{1,12}$")


@dataclass(frozen=True)
class CleanUrl:
    url: str | None  # None when the URL must not be used
    problem: str | None  # INVALID_URL | UNSUPPORTED_SCHEME | URL_CREDENTIAL_REMOVED | INSECURE_LINK
    changed: bool = False  # tracking parameters were removed


def clean_url(raw: str | None, max_chars: int = 2000) -> CleanUrl:
    value = (raw or "").strip()
    if not value or len(value) > max_chars or _WS.search(value):
        return CleanUrl(None, "INVALID_URL")
    try:
        parts = urlsplit(value)
        host = parts.hostname
        _port = parts.port  # raises ValueError on a malformed port
    except ValueError:
        return CleanUrl(None, "INVALID_URL")
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        return CleanUrl(None, "UNSUPPORTED_SCHEME")
    if not host:
        return CleanUrl(None, "INVALID_URL")
    if parts.username is not None or parts.password is not None:
        return CleanUrl(None, "URL_CREDENTIAL_REMOVED")
    query = parse_qsl(parts.query, keep_blank_values=True)
    if any(k.lower() in _CREDENTIAL_PARAMS or k.lower().startswith("x-amz-") for k, _ in query):
        return CleanUrl(None, "URL_CREDENTIAL_REMOVED")
    kept = [(k, v) for k, v in query if not _TRACKING.match(k)]
    changed = len(kept) != len(query)
    rebuilt = urlunsplit((scheme, parts.netloc, parts.path, urlencode(kept) if changed else parts.query, parts.fragment))
    if scheme == "http":
        return CleanUrl(rebuilt, "INSECURE_LINK", changed)
    return CleanUrl(rebuilt, None, changed)


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def video_reference(url: str) -> tuple[str, str] | None:
    """(provider, canonical https URL) for a recognised video page or player URL, else None."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    path = parts.path or ""
    if host in ("youtube.com", "www.youtube.com", "m.youtube.com", "www.youtube-nocookie.com", "youtube-nocookie.com"):
        video_id = None
        if path == "/watch":
            video_id = dict(parse_qsl(parts.query)).get("v")
        elif path.startswith(("/embed/", "/shorts/", "/live/", "/v/")):
            video_id = path.split("/")[2] if len(path.split("/")) > 2 else None
        if video_id and _YOUTUBE_ID.match(video_id):
            return "youtube", f"https://www.youtube.com/watch?v={video_id}"
        return None
    if host == "youtu.be":
        video_id = path.lstrip("/").split("/")[0]
        if _YOUTUBE_ID.match(video_id):
            return "youtube", f"https://www.youtube.com/watch?v={video_id}"
        return None
    if host in ("vimeo.com", "www.vimeo.com", "player.vimeo.com"):
        segments = [s for s in path.split("/") if s]
        if host == "player.vimeo.com" and len(segments) >= 2 and segments[0] == "video":
            segments = segments[1:]
        if segments and _VIMEO_ID.match(segments[0]):
            return "vimeo", f"https://vimeo.com/{segments[0]}"
    return None

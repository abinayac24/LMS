"""Images inside lesson Markdown for course packages.

A package author writes an ordinary relative image reference, ``![Stack](../../files/img/stack.png)``,
and lists the same file as a (non-downloadable) file resource of the lesson. The path is relative to
the lesson's ``bodyFile`` (to the package root for an inline ``bodyMarkdown``). The importer
rewrites each reference to ``![Stack](lms-file:<file id>)``; the learner/staff viewer turns that into
a short-lived signed URL through the existing file-access endpoints, so every image goes through the
same tenant, membership and published-lesson checks as any other course file.

Rules (every failure is a stable code, never a silent fix):
* only references INSIDE the package: no scheme (``http:``, ``data:``, ``lms-file:`` ...), no ``//host``,
  no absolute path, no ``..`` that leaves the package, no characters the package path rules refuse;
* PNG, JPG, JPEG, GIF and WebP only (the resource itself is checked against its magic bytes by the
  validator, like every resource file);
* the image must be one of THAT lesson's file resources (so it is staged, size/type checked, and the
  student file rule finds it on the published revision);
* fenced code blocks and inline code are never scanned, so code samples that contain ``![x](y)`` are
  left alone. Reference-style images (``![x][id]``) are not supported and stay plain text.
"""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from app.modules.lms.services.zip_reader import Issue, ZipLimits, normalize_entry_path

IMAGE_EXTENSIONS = frozenset({"png", "jpg", "jpeg", "gif", "webp"})
FILE_SCHEME = "lms-file:"

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_CODE_SPAN = re.compile(r"(`+)(?:.+?)\1")
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")
# ![alt](dest "optional title") ; dest is <...> or a run without spaces/parentheses
_IMAGE = re.compile(
    r"!\[(?P<alt>[^\]\n]*)\]\(\s*(?P<dest><[^>\n]*>|[^()\s]*)(?P<title>\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)"
)

_MESSAGES = {
    "IMAGE_EXTERNAL_NOT_ALLOWED": "Images must be files inside the package; external or special URLs are not allowed.",
    "IMAGE_PATH_OUTSIDE_PACKAGE": "An image path leaves the package.",
    "IMAGE_PATH_INVALID": "An image path is not valid.",
    "IMAGE_TYPE_NOT_ALLOWED": "Only PNG, JPG, JPEG, GIF and WebP images are allowed.",
    "IMAGE_NOT_DECLARED": "An image used in the lesson text is not one of the lesson's file resources.",
}


class ImageRefError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(_MESSAGES.get(code, code))
        self.code = code
        self.message = _MESSAGES.get(code, code)


@dataclass(frozen=True)
class ImageRef:
    start: int  # offsets of the whole ``![..](..)`` in the text
    end: int
    alt: str
    dest: str  # the destination as written (angle brackets removed)
    title: str  # the optional ``"title"`` part including its leading space, or ""


def _mask_code(line: str) -> str:
    return _CODE_SPAN.sub(lambda m: " " * len(m.group(0)), line)


def iter_image_refs(text: str) -> Iterator[ImageRef]:
    """Image references outside fenced code blocks and inline code, in document order."""
    offset = 0
    fence: tuple[str, int] | None = None
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        match = _FENCE.match(body)
        if fence is None:
            if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
                fence = (match.group(1)[0], len(match.group(1)))
                offset += len(line)
                continue
        else:
            if (
                match
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= fence[1]
                and not match.group(2).strip()
            ):
                fence = None
            offset += len(line)
            continue
        for found in _IMAGE.finditer(_mask_code(body)):
            dest = found.group("dest")
            if dest.startswith("<") and dest.endswith(">"):
                dest = dest[1:-1]
            yield ImageRef(
                offset + found.start(),
                offset + found.end(),
                found.group("alt"),
                dest,
                found.group("title") or "",
            )
        offset += len(line)


def resolve_image_path(dest: str, base_dir: str, limits: ZipLimits) -> str:
    """The package path an image reference points to. ``base_dir`` is the folder of the Markdown
    file ("" for the package root). Raises ``ImageRefError``."""
    if not dest or dest.startswith("//") or _SCHEME.match(dest):
        raise ImageRefError("IMAGE_EXTERNAL_NOT_ALLOWED")
    if dest.startswith("/") or "\\" in dest:
        raise ImageRefError("IMAGE_PATH_INVALID")
    parts = [p for p in base_dir.split("/") if p]
    for segment in dest.split("/"):
        if segment == "..":
            if not parts:
                raise ImageRefError("IMAGE_PATH_OUTSIDE_PACKAGE")
            parts.pop()
        elif segment == ".":
            continue
        elif segment == "":
            raise ImageRefError("IMAGE_PATH_INVALID")
        else:
            parts.append(segment)
    try:
        path = normalize_entry_path("/".join(parts), is_dir=False, limits=limits)
    except ValueError as exc:
        raise ImageRefError("IMAGE_PATH_INVALID") from exc
    if (
        path.rsplit(".", 1)[-1].lower() not in IMAGE_EXTENSIONS
        or "." not in path.rsplit("/", 1)[-1]
    ):
        raise ImageRefError("IMAGE_TYPE_NOT_ALLOWED")
    return path


def base_dir_of(path: str | None) -> str:
    return path.rsplit("/", 1)[0] if path and "/" in path else ""


def check_body_images(
    markdown: str, base_dir: str, declared: set[str], limits: ZipLimits, where: str
) -> list[Issue]:
    """Validation issues of every image reference in one lesson body. ``declared`` = casefolded
    package paths of the lesson's file resources."""
    issues: list[Issue] = []
    for ref in iter_image_refs(markdown):
        try:
            path = resolve_image_path(ref.dest, base_dir, limits)
        except ImageRefError as exc:
            issues.append(Issue(exc.code, exc.message, where))
            continue
        if path.casefold() not in declared:
            issues.append(Issue("IMAGE_NOT_DECLARED", _MESSAGES["IMAGE_NOT_DECLARED"], where))
    return issues


def rewrite_images(text: str, replace: Callable[[ImageRef], str]) -> str:
    """Replace each reference's destination by ``replace(ref)`` (alt text and title are kept)."""
    out: list[str] = []
    last = 0
    for ref in iter_image_refs(text):
        out.append(text[last : ref.start])
        out.append(f"![{ref.alt}]({replace(ref)}{ref.title})")
        last = ref.end
    out.append(text[last:])
    return "".join(out)

"""Validation rules for lesson content: Markdown text, link URLs, publish completeness.

Markdown is stored as plain text and never rendered on the server; the browser renders it with raw
HTML disabled and a sanitizer. Link URLs are restricted to http(s) so a ``javascript:`` or ``data:``
URL can never be stored.
"""

from collections.abc import Sequence
from urllib.parse import urlsplit

LESSON_TYPES = ("text", "document", "video", "link")
MAX_MARKDOWN_CHARS = 100_000
MAX_RESOURCES = 20
MAX_URL_CHARS = 2000

# Structural caps per course (service-enforced; adjustable here only).
MAX_MODULES_PER_COURSE = 200
MAX_SECTIONS_PER_MODULE = 100
MAX_LESSONS_PER_COURSE = 500


def clean_markdown(value: str) -> str:
    """Reject NUL bytes and oversized bodies; keep the author's text otherwise untouched."""
    if "\x00" in value:
        raise ValueError("Content must not contain NUL characters")
    if len(value) > MAX_MARKDOWN_CHARS:
        raise ValueError(f"Content is limited to {MAX_MARKDOWN_CHARS:,} characters")
    return value


def clean_http_url(value: str) -> str:
    """Only absolute http(s) URLs with a host are accepted."""
    value = value.strip()
    if not value or len(value) > MAX_URL_CHARS:
        raise ValueError(f"URL must be 1-{MAX_URL_CHARS} characters")
    if any(ch in value for ch in ("\x00", "\r", "\n", "\t", " ")):
        raise ValueError("URL must not contain whitespace or control characters")
    try:
        parts = urlsplit(value)
    except ValueError as exc:
        raise ValueError("Enter a valid URL") from exc
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise ValueError("Only http:// and https:// links are allowed")
    return value


def publish_problems(
    lesson_type: str, title: str, body_markdown: str, resources: Sequence[tuple[str, bool]]
) -> list[str]:
    """What is missing before a draft may be published. ``resources`` = (kind, is_primary)."""
    problems: list[str] = []
    if not title.strip():
        problems.append("The lesson needs a title.")
    primary = next((kind for kind, is_primary in resources if is_primary), None)
    if lesson_type == "text":
        if not body_markdown.strip():
            problems.append("A text lesson needs content.")
    elif lesson_type == "link":
        if primary != "link":
            problems.append("A link lesson needs a primary external link.")
    elif lesson_type == "video":
        if primary is None:
            problems.append(
                "A video lesson needs a primary video (an external link until file upload is available)."
            )
    elif lesson_type == "document" and primary != "file":
        problems.append(
            "A document lesson needs an uploaded primary file (file upload is not available yet)."
        )
    return problems

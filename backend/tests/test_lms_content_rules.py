"""Unit tests for lesson content rules (no database)."""

import pytest
from app.modules.lms.content_rules import (
    MAX_MARKDOWN_CHARS,
    clean_http_url,
    clean_markdown,
    publish_problems,
)


@pytest.mark.parametrize(
    "url",
    ["https://example.org/a?b=1#c", "http://localhost:8080/x", " https://example.org "],
)
def test_http_urls_accepted(url: str) -> None:
    assert clean_http_url(url) == url.strip()


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "JaVaScRiPt:alert(1)",
        "data:text/html,<script>1</script>",
        "ftp://example.org/f",
        "//example.org/x",
        "https://",
        "https://exa mple.org",
        "https://example.org/\nx",
        "",
        "https://example.org/" + "a" * 2000,
    ],
)
def test_unsafe_urls_rejected(url: str) -> None:
    with pytest.raises(ValueError):
        clean_http_url(url)


def test_markdown_rules() -> None:
    assert clean_markdown("  # kept\n\n") == "  # kept\n\n"
    with pytest.raises(ValueError):
        clean_markdown("a\x00b")
    with pytest.raises(ValueError):
        clean_markdown("x" * (MAX_MARKDOWN_CHARS + 1))
    assert clean_markdown("x" * MAX_MARKDOWN_CHARS)


def test_publish_completeness_per_type() -> None:
    assert publish_problems("text", "T", "body", []) == []
    assert publish_problems("text", "T", "   \n", [])
    assert publish_problems("text", "  ", "body", [])
    assert publish_problems("link", "T", "", [("link", True)]) == []
    assert publish_problems("link", "T", "", [("link", False)])
    assert publish_problems("video", "T", "", [("link", True)]) == []
    assert publish_problems("video", "T", "", [])
    assert publish_problems("document", "T", "", [("file", True)]) == []
    assert publish_problems("document", "T", "", [("link", True)])

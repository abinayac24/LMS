"""Reduce a raw User-Agent header to "browser on operating system" (ADR-0036).

Platform administrators see which device a session belongs to without the raw header (which can
carry device models, build numbers and other fingerprinting detail). The result is built ONLY
from the fixed vocabulary below, so no part of the raw string can ever reach a response.
"""

import re

# Order matters: Edge and Opera also say "Chrome", Chrome also says "Safari", Android says "Linux".
_BROWSERS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Edge", re.compile(r"\bEdg(e|A|iOS)?/")),
    ("Opera", re.compile(r"\b(OPR|Opera)/")),
    ("Firefox", re.compile(r"\b(Firefox|FxiOS)/")),
    ("Chrome", re.compile(r"\b(Chrome|CriOS|Chromium)/")),
    ("Safari", re.compile(r"\bVersion/[\d.]+.*\bSafari/")),
)
_SYSTEMS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Windows", re.compile(r"\bWindows\b")),
    ("Android", re.compile(r"\bAndroid\b")),
    ("iOS", re.compile(r"\b(iPhone|iPad|iPod)\b")),
    ("macOS", re.compile(r"\bMac OS X\b|\bMacintosh\b")),
    ("ChromeOS", re.compile(r"\bCrOS\b")),
    ("Linux", re.compile(r"\bLinux\b")),
)

UNKNOWN_BROWSER = "Unknown browser"
UNKNOWN_SYSTEM = "unknown system"


def _first(raw: str, table: tuple[tuple[str, re.Pattern[str]], ...]) -> str | None:
    for name, pattern in table:
        if pattern.search(raw):
            return name
    return None


def describe_user_agent(raw: str | None) -> str | None:
    """E.g. "Firefox on Windows". None when there was no header at all."""
    if not raw or not raw.strip():
        return None
    browser = _first(raw, _BROWSERS) or UNKNOWN_BROWSER
    system = _first(raw, _SYSTEMS) or UNKNOWN_SYSTEM
    return f"{browser} on {system}"

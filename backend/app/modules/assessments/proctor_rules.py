"""Pure rules for browser-only proctoring (no database, unit-tested).

The browser only REPORTS what it saw; the SERVER decides what counts as a violation, from the
assessment's own proctoring settings, and when the attempt is terminated. Event times from the
browser are stored for the record but never used for a decision.

This is a deterrent and an audit trail, not a guarantee: a determined student can bypass any
browser-only check (a second device, a script), which is why every event is logged for the faculty.
"""

from datetime import datetime
from typing import Any, Literal, get_args

# What the browser may send.
ClientKind = Literal[
    "tab_hidden",
    "tab_visible",
    "window_blur",
    "window_focus",
    "fullscreen_exit",
    "fullscreen_enter",
    "copy",
    "cut",
    "paste",
    "context_menu",
    "connection_lost",
    "connection_restored",
]
CLIENT_KINDS: frozenset[str] = frozenset(get_args(ClientKind))

# What only the server writes.
SERVER_KINDS: frozenset[str] = frozenset(
    {"attempt_started", "attempt_ended", "session_takeover", "connection_gap", "terminated"}
)

#: Plain-words labels, used by the faculty report and the CSV.
LABELS: dict[str, str] = {
    "attempt_started": "Attempt started",
    "attempt_ended": "Attempt ended",
    "tab_hidden": "Switched tab / minimised the window",
    "tab_visible": "Returned to the tab",
    "window_blur": "Window lost focus",
    "window_focus": "Window regained focus",
    "fullscreen_exit": "Left full screen",
    "fullscreen_enter": "Entered full screen",
    "copy": "Tried to copy",
    "cut": "Tried to cut",
    "paste": "Tried to paste",
    "context_menu": "Opened the right-click menu",
    "connection_lost": "Connection lost",
    "connection_restored": "Connection restored",
    "connection_gap": "No signal from the browser",
    "session_takeover": "Attempt opened in another tab",
    "terminated": "Terminated: violation limit reached",
}

# kind -> (proctoring setting that switches it on, dedup family)
_COUNTED: dict[str, tuple[str, str]] = {
    "tab_hidden": ("detect_tab_switch", "focus"),
    "window_blur": ("detect_tab_switch", "focus"),
    "fullscreen_exit": ("fullscreen", "fullscreen"),
    "copy": ("block_clipboard", "clipboard"),
    "cut": ("block_clipboard", "clipboard"),
    "paste": ("block_clipboard", "clipboard"),
    "context_menu": ("block_context_menu", "context"),
}

#: One real action often raises two events (switching tab fires ``tab_hidden`` AND ``window_blur``).
#: Within this many seconds, a second counted event of the same family is logged but not counted.
DEDUP_SECONDS = 2.0

#: A heartbeat is expected about every 20 s; a longer silence is logged as a connection gap.
GAP_SECONDS = 75
MAX_EVENTS_PER_ATTEMPT = 5000
MAX_BATCH = 50


def family(kind: str) -> str | None:
    entry = _COUNTED.get(kind)
    return entry[1] if entry else None


def is_enabled(settings: dict[str, Any]) -> bool:
    return bool(settings.get("enabled"))


def max_violations(settings: dict[str, Any]) -> int:
    return max(1, int(settings.get("max_violations", 3)))


def would_count(kind: str, settings: dict[str, Any]) -> bool:
    """True when this kind is a violation under THESE settings (before de-duplication)."""
    entry = _COUNTED.get(kind)
    return bool(is_enabled(settings) and entry and settings.get(entry[0]))


def should_count(
    kind: str, settings: dict[str, Any], last_counted: dict[str, datetime], at: datetime
) -> bool:
    if not would_count(kind, settings):
        return False
    fam = family(kind)
    last = last_counted.get(fam) if fam else None
    return not (last is not None and (at - last).total_seconds() < DEDUP_SECONDS)


def limit_reached(count: int, settings: dict[str, Any]) -> bool:
    return count >= max_violations(settings)


def sanitize_detail(detail: dict[str, Any] | None) -> dict[str, Any]:
    """Keep the browser's note small and flat: at most 8 keys, scalars only, strings cut to 200."""
    out: dict[str, Any] = {}
    for key, value in list((detail or {}).items())[:8]:
        if (
            not isinstance(key, str)
            or not isinstance(value, (str, int, float, bool))
            and value is not None
        ):
            continue
        out[key[:40]] = value[:200] if isinstance(value, str) else value
    return out


def label(kind: str) -> str:
    return LABELS.get(kind, kind.replace("_", " ").capitalize())

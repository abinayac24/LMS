"""The User-Agent reducer returns only fixed vocabulary (ADR-0036)."""

import re

import pytest

from app.auth.user_agent import UNKNOWN_BROWSER, UNKNOWN_SYSTEM, describe_user_agent

WIN_CHROME = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
    " Chrome/131.0.0.0 Safari/537.36"
)
WIN_EDGE = WIN_CHROME + " Edg/131.0.2903.86"
MAC_SAFARI = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15 (KHTML, like Gecko)"
    " Version/18.1 Safari/605.1.15"
)
LINUX_FIREFOX = "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0"
ANDROID_CHROME = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8 Build/AP2A.240905.003) AppleWebKit/537.36"
    " (KHTML, like Gecko) Chrome/131.0.6778.81 Mobile Safari/537.36"
)
IPHONE_SAFARI = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15"
    " (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
)
OPERA = WIN_CHROME + " OPR/115.0.0.0"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (WIN_CHROME, "Chrome on Windows"),
        (WIN_EDGE, "Edge on Windows"),
        (OPERA, "Opera on Windows"),
        (MAC_SAFARI, "Safari on macOS"),
        (LINUX_FIREFOX, "Firefox on Linux"),
        (ANDROID_CHROME, "Chrome on Android"),
        (IPHONE_SAFARI, "Safari on iOS"),
        ("curl/8.5.0", f"{UNKNOWN_BROWSER} on {UNKNOWN_SYSTEM}"),
        ("testclient", f"{UNKNOWN_BROWSER} on {UNKNOWN_SYSTEM}"),
    ],
)
def test_reduces_to_browser_and_system(raw: str, expected: str) -> None:
    assert describe_user_agent(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "   "])
def test_no_header_gives_none(raw: str | None) -> None:
    assert describe_user_agent(raw) is None


@pytest.mark.parametrize(
    "raw", [WIN_CHROME, ANDROID_CHROME, IPHONE_SAFARI, "<script>x</script> secret-device-42"]
)
def test_no_part_of_the_raw_string_survives(raw: str) -> None:
    described = describe_user_agent(raw)
    assert described is not None
    # Nothing beyond the fixed vocabulary: no versions, device models or build ids.
    assert not re.search(r"\d", described)
    for fragment in ("Pixel", "Build", "Win64", "script", "secret", "Mozilla", "AppleWebKit"):
        assert fragment not in described
    assert re.fullmatch(r"[A-Za-z ]+ on [A-Za-z ]+", described)

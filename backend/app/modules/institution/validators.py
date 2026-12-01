"""Field validators shared by the institution profile, campuses and departments.

Each returns the normalised value or raises ``ValueError`` (pydantic turns that into a
field-level 400). Pure functions: easy to unit-test and reuse in later sprints.
"""

import re
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_EMAIL = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]{2,}$")
_PHONE_CHARS = re.compile(r"^\+?[0-9 ()\-.]+$")
_COUNTRY = re.compile(r"^[A-Za-z]{2}$")
_LOCALE = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
_HTTPS = re.compile(r"^https://[^\s/$.?#][^\s]*$", re.IGNORECASE)


@lru_cache(maxsize=512)
def _zone_exists(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return False
    return True


def timezone_name(value: str) -> str:
    value = value.strip()
    # IANA names look like "Asia/Kolkata" or "UTC"; this also rejects paths like "../etc".
    if not re.fullmatch(
        r"[A-Za-z][A-Za-z0-9_+\-]*(/[A-Za-z0-9_+\-]+){0,2}", value
    ) or not _zone_exists(value):
        raise ValueError("Enter a valid IANA timezone, for example Asia/Kolkata")
    return value


def email_address(value: str) -> str:
    value = value.strip()
    if len(value) > 254 or not _EMAIL.match(value):
        raise ValueError("Enter a valid email address")
    return value.lower()


def phone_number(value: str) -> str:
    """Loose international check: optional +, 7-15 digits, only common separators."""
    value = value.strip()
    digits = re.sub(r"\D", "", value)
    if not _PHONE_CHARS.match(value) or not 7 <= len(digits) <= 15:
        raise ValueError("Enter a valid phone number, for example +91 44 1234 5678")
    return value


def https_url(value: str) -> str:
    value = value.strip()
    if len(value) > 300 or not _HTTPS.match(value):
        raise ValueError("Enter a valid website address starting with https://")
    return value


def country_code(value: str) -> str:
    value = value.strip()
    if not _COUNTRY.match(value):
        raise ValueError("Enter a two-letter country code, for example IN")
    return value.upper()


def locale_tag(value: str) -> str:
    value = value.strip()
    if not _LOCALE.match(value):
        raise ValueError("Enter a locale such as en or en-IN")
    return value

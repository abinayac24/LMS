"""Password policy (configuration-driven; NIST-style: length over composition rules).

Rules: minimum and maximum length from settings, not a well-known password, not built from the
person's email or name, not one repeated character or a trivial sequence. There are no "must
contain a symbol" rules (they push people to predictable patterns). Used wherever a password is
SET (invitation acceptance, later password change/reset); login never reveals the policy.
"""

import re
from typing import Any

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError

# Well-known passwords that are long enough to pass the length rule. Lower-case; matched after
# stripping surrounding whitespace. Extend by adding lines; it is a floor, not a breach corpus.
COMMON_PASSWORDS = frozenset(
    {
        "password1234",
        "password12345",
        "passwordpassword",
        "123456789012",
        "1234567890123",
        "12345678901234",
        "qwertyuiop12",
        "qwertyuiopasdf",
        "qwertyuiop123",
        "iloveyou1234",
        "administrator",
        "administrator1",
        "changemechangeme",
        "letmeinletmein",
        "welcome12345",
        "welcome123456",
        "abcdefghijkl",
        "abcdefghijklmnop",
        "agnohire12345",
        "agnohirelms12",
    }
)

_SEQUENCES = ("0123456789", "abcdefghijklmnopqrstuvwxyz", "qwertyuiopasdfghjklzxcvbnm")
_TOKEN_SPLIT = re.compile(r"[^a-z0-9]+")


def _is_trivial(candidate: str) -> bool:
    if len(set(candidate)) == 1:
        return True
    return any(candidate in seq or candidate in seq[::-1] for seq in _SEQUENCES)


def _personal_tokens(email: str | None, full_name: str | None) -> set[str]:
    tokens: set[str] = set()
    if email:
        tokens.add(email.lower().split("@")[0])
    if full_name:
        tokens.update(_TOKEN_SPLIT.split(full_name.lower()))
    return {t for t in tokens if len(t) >= 4}


def password_violations(
    password: str,
    *,
    email: str | None = None,
    full_name: str | None = None,
    settings: Settings | None = None,
) -> list[dict[str, Any]]:
    """Every rule the password breaks, as client-safe error details (empty list means OK)."""
    cfg = settings or get_settings()
    problems: list[tuple[str, str]] = []
    if len(password) < cfg.password_min_length:
        problems.append(("too_short", f"Use at least {cfg.password_min_length} characters."))
    if len(password) > cfg.password_max_length:
        problems.append(("too_long", f"Use at most {cfg.password_max_length} characters."))
    lowered = password.strip().lower()
    if lowered in COMMON_PASSWORDS or _is_trivial(lowered):
        problems.append(("too_common", "This password is too easy to guess."))
    if email and lowered == email.lower():
        problems.append(("matches_email", "The password must not be your email address."))
    elif any(token in lowered for token in _personal_tokens(email, full_name)):
        problems.append(
            (
                "contains_personal_info",
                "Do not build the password from your name or email.",
            )
        )
    return [
        {"field": "password", "location": "body", "code": code, "message": message}
        for code, message in problems
    ]


def enforce_password_policy(
    password: str, *, email: str | None = None, full_name: str | None = None
) -> None:
    """Raise a 422 `WEAK_PASSWORD` AppError listing every broken rule."""
    details = password_violations(password, email=email, full_name=full_name)
    if details:
        raise AppError(422, "WEAK_PASSWORD", "Password does not meet the password policy", details)

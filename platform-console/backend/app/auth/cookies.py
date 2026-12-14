"""The refresh-token cookie and the CSRF guard for the endpoints that use it.

The refresh token never reaches JavaScript: it travels only in an httpOnly, Secure,
SameSite=Strict cookie whose Path is limited to the auth endpoints of ONE surface, so a tenant
cookie is never sent to platform routes and neither is sent to ordinary API routes.

Access tokens travel in the Authorization header, which a cross-site request cannot add, so API
routes are not CSRF-exposed. The cookie-bearing endpoints (login, refresh, logout) additionally
require an allow-listed `Origin` and a custom request header: a cross-site page cannot send the
header without a CORS preflight, which this API never approves (ADR-0025).
"""

from fastapi import Request, Response

from app.auth.tokens import Audience
from app.core.config import get_settings
from app.core.exceptions import AppError

CSRF_HEADER = "x-requested-with"
CSRF_HEADER_VALUE = "agnohire"

_COOKIES: dict[Audience, tuple[str, str]] = {
    # audience: (cookie name, cookie path)
    "tenant": ("agnohire_refresh", "/api/v1/auth"),
    "platform": ("agnohire_platform_refresh", "/api/v1/platform/auth"),
}


def refresh_cookie_name(audience: Audience) -> str:
    return _COOKIES[audience][0]


def set_refresh_cookie(response: Response, audience: Audience, raw_token: str) -> None:
    settings = get_settings()
    name, path = _COOKIES[audience]
    response.set_cookie(
        key=name,
        value=raw_token,
        max_age=settings.refresh_token_ttl_days * 24 * 3600,
        path=path,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def clear_refresh_cookie(response: Response, audience: Audience) -> None:
    settings = get_settings()
    name, path = _COOKIES[audience]
    response.delete_cookie(
        key=name,
        path=path,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def require_csrf_guard(request: Request) -> None:
    """FastAPI dependency for cookie endpoints: allow-listed Origin AND the custom header."""
    origin = (request.headers.get("origin") or "").rstrip("/")
    allowed = origin in get_settings().cors_allowed_origins
    if not allowed or request.headers.get(CSRF_HEADER) != CSRF_HEADER_VALUE:
        raise AppError(403, "CSRF_REJECTED", "Request origin was rejected")

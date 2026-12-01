"""Refresh-token cookie: HttpOnly, SameSite=Strict, scoped to the auth routes.

The cookie name depends on the portal (see ``auth/portal.py``) so the Admin and Student portals,
which share a host in development, never overwrite each other's session.
"""

from fastapi import Response

from app.core.config import Settings
from app.modules.auth.portal import Portal, refresh_cookie_name


def _cookie_path(settings: Settings) -> str:
    return f"{settings.api_prefix}/auth"


def set_refresh_cookie(
    response: Response, settings: Settings, token: str, portal: Portal | None = None
) -> None:
    response.set_cookie(
        key=refresh_cookie_name(settings, portal),
        value=token,
        max_age=settings.refresh_ttl_days * 86400,
        path=_cookie_path(settings),
        domain=settings.cookie_domain,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def clear_refresh_cookie(
    response: Response, settings: Settings, portal: Portal | None = None
) -> None:
    response.delete_cookie(
        key=refresh_cookie_name(settings, portal),
        path=_cookie_path(settings),
        domain=settings.cookie_domain,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )

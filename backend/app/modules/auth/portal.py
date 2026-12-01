"""Which portal (UI) a request comes from: ``X-Portal: student`` or ``admin``.

The Student Portal and the Admin Portal are separate frontends. Each sends its own header; the
API then refuses accounts of the wrong kind at sign-in and refresh and uses a portal-specific
refresh cookie (browsers share cookies across ports on one host). A request without the header
(API clients, scripts) is not portal-restricted, exactly as before.
"""

from typing import Literal

from fastapi import Request

from app.core.config import Settings
from app.core.errors import ForbiddenError

Portal = Literal["student", "admin"]
HEADER = "x-portal"


def portal_of(request: Request) -> Portal | None:
    value = request.headers.get(HEADER, "").strip().lower()
    return "student" if value == "student" else "admin" if value == "admin" else None


def refresh_cookie_name(settings: Settings, portal: Portal | None) -> str:
    return (
        settings.student_refresh_cookie_name
        if portal == "student"
        else settings.refresh_cookie_name
    )


def assert_portal_allows(portal: Portal | None, user_type: str) -> None:
    """Student accounts belong to the Student Portal; every other account type to the Admin Portal."""
    if portal == "student" and user_type != "student":
        raise ForbiddenError(
            "This account signs in on the administration portal, not the Student Portal.",
            code="WRONG_PORTAL",
        )
    if portal == "admin" and user_type == "student":
        raise ForbiddenError(
            "Student accounts sign in on the Student Portal. Ask your institution for its address.",
            code="WRONG_PORTAL",
        )

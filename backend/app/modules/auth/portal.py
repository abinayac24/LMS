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

Portal = Literal["student", "admin", "platform"]
HEADER = "x-portal"


def portal_of(request: Request) -> Portal | None:
    value = request.headers.get(HEADER, "").strip().lower()
    return value if value in ("student", "admin", "platform") else None  # type: ignore[return-value]


def refresh_cookie_name(settings: Settings, portal: Portal | None) -> str:
    return (
        settings.student_refresh_cookie_name
        if portal == "student"
        else settings.refresh_cookie_name
    )


def assert_portal_allows(portal: Portal | None, user_type: str) -> None:
    """Student accounts belong to the Student Portal; every other account type to the Admin Portal.
    The platform console (5172) has its own identity and sign-in endpoint: no institution account
    (staff or student) ever signs in, or refreshes, through it."""
    if portal == "platform":
        raise ForbiddenError(
            "Institution accounts sign in on their institution's own address, not on the "
            "platform console.",
            code="WRONG_PORTAL",
        )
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

"""Authentication of the Super Admin console's server-to-server calls (shared secret)."""

import hmac
from collections.abc import AsyncIterator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_settings_dep
from app.authz.dependencies import AUTHZ_MARKER
from app.core.config import Settings
from app.core.errors import ServiceUnavailableError, UnauthorizedError
from app.db.tenant_context import bind_platform

MIN_KEY_LENGTH = 32


async def require_console_service(
    request: Request, settings: Settings = Depends(get_settings_dep)
) -> None:
    """The ONE marker of a console route. Fails closed: with no key configured every call is
    refused, so an unconfigured deployment cannot be reached by guessing."""
    secret = (
        settings.platform_service_key.get_secret_value() if settings.platform_service_key else ""
    )
    if len(secret) < MIN_KEY_LENGTH:
        raise ServiceUnavailableError("The console link is not configured", code="LINK_DISABLED")
    scheme, _, presented = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not hmac.compare_digest(
        presented.strip().encode(), secret.encode()
    ):
        raise UnauthorizedError("Invalid service credentials", code="SERVICE_UNAUTHORIZED")


setattr(require_console_service, AUTHZ_MARKER, "service")


async def get_console_db(request: Request) -> AsyncIterator[AsyncSession]:
    """A platform-context session (no tenant bound until a call names one)."""
    async with request.app.state.session_factory() as session:
        await bind_platform(session)
        try:
            yield session
        finally:
            if session.in_transaction():
                await session.rollback()

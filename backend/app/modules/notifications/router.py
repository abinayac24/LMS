"""Per-institution outgoing email settings (``/api/v1/institution/email-settings``).

The SMTP password is encrypted before it is stored and is never returned: responses only say
whether one is set. An institution without its own settings falls back to the platform default.
"""

import re
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends
from pydantic import StringConstraints, model_validator
from sqlalchemy import update

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.config import get_settings
from app.core.errors import BusinessRuleError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.crud.toolkit import audit
from app.modules.notifications.crypto import encrypt_secret
from app.modules.notifications.email import OutgoingEmail, send_emails_detailed
from app.modules.notifications.smtp_config import (
    SETTINGS_KEY,
    Source,
    enforce_public_target,
    platform_config,
    resolve_smtp,
    validate_target,
)
from app.modules.tenants.models import Tenant

router = APIRouter(prefix="/institution/email-settings", tags=["institution"])

_EMAIL = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")
Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=253)]


class EmailSettingsOut(CamelModel):
    enabled: bool
    host: str | None = None
    port: int = 587
    security: Literal["starttls", "ssl", "none"] = "starttls"
    username: str | None = None
    password_set: bool = False
    from_address: str | None = None
    from_name: str | None = None
    sign_in_url: str | None = None
    # Which server is actually used right now, and whether a platform default exists.
    active_source: Source = "none"
    platform_default_available: bool = False


class EmailSettingsUpdate(StrictRequest):
    enabled: bool
    host: Text | None = None
    port: int = 587
    security: Literal["starttls", "ssl", "none"] = "starttls"
    username: Text | None = None
    password: Annotated[str, StringConstraints(max_length=512)] | None = None  # None = keep
    clear_password: bool = False
    from_address: Text | None = None
    from_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = (
        None
    )
    sign_in_url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = (
        None
    )

    @model_validator(mode="after")
    def _check(self) -> "EmailSettingsUpdate":
        problems: list[dict[str, str]] = []
        if not 1 <= int(self.port) <= 65535:
            problems.append({"field": "port", "message": "Enter a port between 1 and 65535"})
        if self.from_address and not _EMAIL.match(self.from_address):
            problems.append({"field": "fromAddress", "message": "Enter a valid email address"})
        if self.sign_in_url and not self.sign_in_url.lower().startswith(("http://", "https://")):
            problems.append(
                {"field": "signInUrl", "message": "Must start with http:// or https://"}
            )
        if self.enabled:
            if not self.host:
                problems.append({"field": "host", "message": "Enter the SMTP server host"})
            if not self.from_address:
                problems.append({"field": "fromAddress", "message": "Enter the sender address"})
        if problems:
            raise ValidationFailedError("Invalid email settings", details=problems)
        return self


class EmailTestResult(CamelModel):
    sent: bool
    to: str
    source: Source
    error: str | None = None


async def _tenant(ctx: AuthContext) -> Tenant:
    tenant = await ctx.db.get(Tenant, ctx.tenant_id)
    if tenant is None:
        raise NotFoundError("Institution not found")
    return tenant


def _out(tenant: Tenant) -> EmailSettingsOut:
    settings = get_settings()
    raw: dict[str, Any] = (tenant.settings or {}).get(SETTINGS_KEY, {})
    _config, source = resolve_smtp(settings, tenant.settings)
    return EmailSettingsOut(
        enabled=bool(raw.get("enabled")),
        host=raw.get("host"),
        port=int(raw.get("port") or 587),
        security=raw.get("security") or "starttls",
        username=raw.get("username"),
        password_set=bool(raw.get("passwordEnc")),
        from_address=raw.get("fromAddress"),
        from_name=raw.get("fromName"),
        sign_in_url=raw.get("signInUrl"),
        active_source=source,
        platform_default_available=platform_config(settings) is not None,
    )


@router.get("", response_model=Envelope[EmailSettingsOut], summary="Email (SMTP) settings")
async def get_email_settings(
    ctx: AuthContext = Depends(require_permission(P.INSTITUTION_EMAIL_MANAGE)),
) -> dict[str, Any]:
    return ok(_out(await _tenant(ctx)))


@router.put("", response_model=Envelope[EmailSettingsOut], summary="Save email (SMTP) settings")
async def update_email_settings(
    body: EmailSettingsUpdate,
    ctx: AuthContext = Depends(require_permission(P.INSTITUTION_EMAIL_MANAGE)),
) -> dict[str, Any]:
    settings = get_settings()
    tenant = await _tenant(ctx)
    existing: dict[str, Any] = dict((tenant.settings or {}).get(SETTINGS_KEY, {}))

    if body.enabled and body.host:
        await validate_target(settings, body.host, int(body.port))

    password_enc = existing.get("passwordEnc")
    password_changed = False
    if body.clear_password or not body.username:
        password_enc, password_changed = None, password_enc is not None
    if body.password:
        password_enc, password_changed = encrypt_secret(settings, body.password), True
    if body.enabled and body.username and not password_enc:
        raise ValidationFailedError(
            "Invalid email settings",
            details=[{"field": "password", "message": "Enter the SMTP password"}],
        )

    new_value = {
        "enabled": body.enabled,
        "host": body.host or None,
        "port": int(body.port),
        "security": body.security,
        "username": body.username or None,
        "passwordEnc": password_enc,
        "fromAddress": body.from_address or None,
        "fromName": body.from_name or None,
        "signInUrl": body.sign_in_url or None,
    }
    merged = dict(tenant.settings or {})
    merged[SETTINGS_KEY] = new_value
    await ctx.db.execute(update(Tenant).where(Tenant.id == ctx.tenant_id).values(settings=merged))
    await ctx.db.flush()
    ctx.db.expire(tenant)
    await audit(
        ctx,
        "institution.email_settings.updated",
        "tenant",
        ctx.tenant_id,
        {  # never the password itself
            "enabled": body.enabled,
            "host": body.host,
            "port": int(body.port),
            "security": body.security,
            "username_set": bool(body.username),
            "password_changed": password_changed,
        },
    )
    await ctx.db.commit()
    return ok(_out(await _tenant(ctx)))


@router.post(
    "/test",
    response_model=Envelope[EmailTestResult],
    summary="Send a test email to the signed-in user using the active settings",
)
async def send_test_email(
    ctx: AuthContext = Depends(require_permission(P.INSTITUTION_EMAIL_MANAGE)),
) -> dict[str, Any]:
    settings = get_settings()
    tenant = await _tenant(ctx)
    config, source = resolve_smtp(settings, tenant.settings)
    if config is None:
        raise BusinessRuleError("Email is not configured. Save and enable the settings first.")
    mail = OutgoingEmail(
        to=ctx.email,
        subject=f"Test email from {ctx.tenant.name}",
        text=(
            f"Hello {ctx.full_name},\n\nThis is a test message from {ctx.tenant.name}. "
            "If you can read it, your email settings work and new users will receive their "
            "login details.\n"
        ),
    )
    (error,) = await send_emails_detailed(
        config, [mail], enforce_public=enforce_public_target(settings)
    )
    await audit(
        ctx,
        "institution.email_settings.tested",
        "tenant",
        ctx.tenant_id,
        {"delivered": error is None, "source": source},
    )
    await ctx.db.commit()
    return ok(EmailTestResult(sent=error is None, to=ctx.email, source=source, error=error))

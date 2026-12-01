"""Platform-wide outgoing email (SMTP), edited by a Platform Admin in the app.

Stored in ``platform_settings`` (key ``email``; platform-only RLS). The password is encrypted with
the same helper as institution SMTP passwords and is never returned: responses only say whether one
is set. Used for mail the platform itself sends (institution administrator invitations). When
nothing is saved here the environment ``SMTP_*`` values remain the fallback.
"""

import re
from typing import Annotated, Any, Literal

from pydantic import StringConstraints, model_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BusinessRuleError, ValidationFailedError
from app.core.schemas import CamelModel, StrictRequest
from app.modules.notifications.crypto import decrypt_secret, encrypt_secret
from app.modules.notifications.email import OutgoingEmail, send_emails_detailed
from app.modules.notifications.smtp_config import (
    SmtpConfig,
    enforce_public_target,
    platform_config,
    validate_target,
)
from app.modules.platform.audit import record_platform_audit
from app.modules.platform.deps import PlatformContext
from app.modules.platform.models import PlatformSetting

KEY = "email"
Source = Literal["app", "environment", "none"]
_EMAIL = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")
Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=253)]


class PlatformEmailOut(CamelModel):
    enabled: bool
    host: str | None = None
    port: int = 587
    security: Literal["starttls", "ssl", "none"] = "starttls"
    username: str | None = None
    password_set: bool = False
    from_address: str | None = None
    from_name: str | None = None
    # Where mail is sent from right now: these saved settings, the server environment, or nowhere.
    active_source: Source = "none"


class PlatformEmailUpdate(StrictRequest):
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

    @model_validator(mode="after")
    def _check(self) -> "PlatformEmailUpdate":
        problems: list[dict[str, str]] = []
        if not 1 <= int(self.port) <= 65535:
            problems.append({"field": "port", "message": "Enter a port between 1 and 65535"})
        if self.from_address and not _EMAIL.match(self.from_address):
            problems.append({"field": "fromAddress", "message": "Enter a valid email address"})
        if self.enabled:
            if not self.host:
                problems.append({"field": "host", "message": "Enter the SMTP server host"})
            if not self.from_address:
                problems.append({"field": "fromAddress", "message": "Enter the sender address"})
        if problems:
            raise ValidationFailedError("Invalid email settings", details=problems)
        return self


class PlatformEmailTest(CamelModel):
    sent: bool
    to: str
    error: str | None = None


async def _row(db: AsyncSession) -> PlatformSetting | None:
    return await db.get(PlatformSetting, KEY)


def _saved_config(settings: Settings, raw: dict[str, Any]) -> SmtpConfig | None:
    if not raw.get("enabled") or not raw.get("host") or not raw.get("fromAddress"):
        return None
    password = decrypt_secret(settings, raw["passwordEnc"]) if raw.get("passwordEnc") else None
    return SmtpConfig(
        host=raw["host"],
        port=int(raw.get("port") or 587),
        security=raw.get("security") or "starttls",
        username=raw.get("username") or None,
        password=password,
        from_address=raw["fromAddress"],
        from_name=raw.get("fromName") or "",
        timeout=settings.smtp_timeout_seconds,
    )


async def resolve_platform_smtp(
    db: AsyncSession, settings: Settings
) -> tuple[SmtpConfig | None, Source]:
    """Saved in-app settings win; otherwise the environment default; otherwise none."""
    row = await _row(db)
    saved = _saved_config(settings, row.value) if row is not None else None
    if saved is not None:
        return saved, "app"
    env = platform_config(settings)
    return (env, "environment") if env is not None else (None, "none")


async def get_email_settings(ctx: PlatformContext) -> PlatformEmailOut:
    row = await _row(ctx.db)
    raw: dict[str, Any] = row.value if row is not None else {}
    _config, source = await resolve_platform_smtp(ctx.db, ctx.settings)
    return PlatformEmailOut(
        enabled=bool(raw.get("enabled")),
        host=raw.get("host"),
        port=int(raw.get("port") or 587),
        security=raw.get("security") or "starttls",
        username=raw.get("username"),
        password_set=bool(raw.get("passwordEnc")),
        from_address=raw.get("fromAddress"),
        from_name=raw.get("fromName"),
        active_source=source,
    )


async def save_email_settings(ctx: PlatformContext, body: PlatformEmailUpdate) -> PlatformEmailOut:
    if body.enabled and body.host:
        await validate_target(ctx.settings, body.host, int(body.port))
    row = await _row(ctx.db)
    existing: dict[str, Any] = dict(row.value) if row is not None else {}

    password_enc = existing.get("passwordEnc")
    password_changed = False
    if body.clear_password or not body.username:
        password_enc, password_changed = None, password_enc is not None
    if body.password:
        password_enc, password_changed = encrypt_secret(ctx.settings, body.password), True
    if body.enabled and body.username and not password_enc:
        raise ValidationFailedError(
            "Invalid email settings",
            details=[{"field": "password", "message": "Enter the SMTP password"}],
        )

    value = {
        "enabled": body.enabled,
        "host": body.host or None,
        "port": int(body.port),
        "security": body.security,
        "username": body.username or None,
        "passwordEnc": password_enc,
        "fromAddress": body.from_address or None,
        "fromName": body.from_name or None,
    }
    if row is None:
        ctx.db.add(PlatformSetting(key=KEY, value=value, updated_by=ctx.admin_id))
    else:
        row.value = value
        row.updated_by = ctx.admin_id
    await record_platform_audit(
        ctx.db,
        action="platform.email_settings.updated",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="platform_settings",
        metadata={  # never the password itself
            "enabled": body.enabled,
            "host": body.host,
            "port": int(body.port),
            "security": body.security,
            "username_set": bool(body.username),
            "password_changed": password_changed,
        },
    )
    await ctx.db.commit()
    return await get_email_settings(ctx)


async def send_test_email(ctx: PlatformContext) -> PlatformEmailTest:
    config, _source = await resolve_platform_smtp(ctx.db, ctx.settings)
    if config is None:
        raise BusinessRuleError("Email is not configured. Save and enable the settings first.")
    mail = OutgoingEmail(
        to=ctx.admin_email,
        subject="Test email from AgnoHire LMS platform",
        text=(
            f"Hello {ctx.admin_name},\n\nThis is a test message from the AgnoHire LMS platform. "
            "If you can read it, your email settings work and institution administrators will "
            "receive their invitations.\n"
        ),
    )
    (error,) = await send_emails_detailed(
        config, [mail], enforce_public=enforce_public_target(ctx.settings)
    )
    await record_platform_audit(
        ctx.db,
        action="platform.email_settings.tested",
        meta=ctx.meta,
        actor_admin_id=ctx.admin_id,
        entity_type="platform_settings",
        metadata={"delivered": error is None},
        outcome="success" if error is None else "failed",
    )
    await ctx.db.commit()
    return PlatformEmailTest(sent=error is None, to=ctx.admin_email, error=error)

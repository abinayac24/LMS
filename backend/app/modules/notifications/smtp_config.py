"""Which SMTP server to use: the institution's own settings, else the platform default (env)."""

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from email.utils import parseaddr
from typing import Any, Literal

from app.core.config import Settings
from app.core.errors import ValidationFailedError
from app.modules.notifications.crypto import decrypt_secret

Security = Literal["starttls", "ssl", "none"]
Source = Literal["institution", "platform", "none"]
PRODUCTION_PORTS = frozenset({25, 465, 587, 2525})
SETTINGS_KEY = "email"


@dataclass(frozen=True)
class SmtpConfig:
    host: str
    port: int
    security: Security
    username: str | None
    password: str | None
    from_address: str
    from_name: str
    timeout: int
    sign_in_url: str | None = None


def platform_config(settings: Settings) -> SmtpConfig | None:
    if settings.smtp_host is None:
        return None
    name, address = parseaddr(settings.mail_from)
    security: Security = (
        "ssl" if settings.smtp_use_ssl else "starttls" if settings.smtp_starttls else "none"
    )
    return SmtpConfig(
        host=settings.smtp_host,
        port=settings.smtp_port,
        security=security,
        username=settings.smtp_username,
        password=settings.smtp_password.get_secret_value() if settings.smtp_password else None,
        from_address=address,
        from_name=name,
        timeout=settings.smtp_timeout_seconds,
    )


def institution_config(settings: Settings, tenant_settings: dict[str, Any]) -> SmtpConfig | None:
    raw = tenant_settings.get(SETTINGS_KEY)
    if not raw or not raw.get("enabled") or not raw.get("host") or not raw.get("fromAddress"):
        return None
    password = None
    if raw.get("passwordEnc"):
        password = decrypt_secret(settings, raw["passwordEnc"])
    return SmtpConfig(
        host=raw["host"],
        port=int(raw.get("port") or 587),
        security=raw.get("security") or "starttls",
        username=raw.get("username") or None,
        password=password,
        from_address=raw["fromAddress"],
        from_name=raw.get("fromName") or "",
        timeout=settings.smtp_timeout_seconds,
        sign_in_url=raw.get("signInUrl") or None,
    )


def resolve_smtp(
    settings: Settings, tenant_settings: dict[str, Any] | None
) -> tuple[SmtpConfig | None, Source]:
    own = institution_config(settings, tenant_settings or {})
    if own is not None:
        return own, "institution"
    fallback = platform_config(settings)
    return (fallback, "platform") if fallback is not None else (None, "none")


def enforce_public_target(settings: Settings) -> bool:
    """Outside development/test an institution may not point the server at internal hosts."""
    return settings.env in ("staging", "production")


def assert_public_target(host: str, port: int) -> None:
    """SSRF guard: a tenant-supplied SMTP target must be a standard mail port on a public IP."""
    if port not in PRODUCTION_PORTS:
        raise ValueError(f"Port {port} is not allowed (use 25, 465, 587 or 2525)")
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Cannot resolve host {host!r}") from exc
    for info in infos:
        if not ipaddress.ip_address(str(info[4][0])).is_global:
            raise ValueError("The SMTP host must be a public address")


async def validate_target(settings: Settings, host: str, port: int) -> None:
    if not enforce_public_target(settings):
        return
    try:
        await asyncio.to_thread(assert_public_target, host, port)
    except ValueError as exc:
        raise ValidationFailedError(
            "SMTP server not allowed", details=[{"field": "host", "message": str(exc)}]
        ) from exc

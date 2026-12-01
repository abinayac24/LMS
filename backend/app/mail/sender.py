"""Outgoing mail behind a small interface, so the provider can change without touching callers.

`SmtpSender` uses the standard library (`smtplib`): Mailpit locally, any SMTP relay (Brevo, SES,
Gmail with an app password, Microsoft 365 where basic login is allowed) in a real deployment.
Where the settings come from (the portal first, then the environment) is `mail/config.py`.
Message bodies and links are secrets-in-transit (an invitation link IS the credential): this module
never logs them, and errors carry only a short code.
"""

import smtplib
import ssl
from dataclasses import dataclass, field
from datetime import datetime
from email.message import EmailMessage
from typing import Literal, Protocol

from app.core.config import Settings, get_settings

Security = Literal["none", "starttls", "ssl"]
SECURITY_MODES: tuple[Security, ...] = ("none", "starttls", "ssl")
SMTP_TIMEOUT_SECONDS = 10


class MailNotConfiguredError(Exception):
    """No SMTP host is configured (the job is retried: configuring mail later fixes it)."""


class MailDeliveryError(Exception):
    """The server did not take the message (retryable)."""


class MailSender(Protocol):
    def send(self, message: EmailMessage) -> None: ...


@dataclass(frozen=True)
class SmtpConfig:
    """Everything needed to open one SMTP connection. The password never appears in a repr."""

    host: str
    port: int
    security: Security
    mail_from: str
    username: str | None = None
    password: str | None = field(default=None, repr=False)
    source: Literal["portal", "environment"] = "environment"


def config_from_settings(cfg: Settings | None = None) -> SmtpConfig:
    """The environment's SMTP settings (`AGNOHIRE_SMTP_*`)."""
    cfg = cfg or get_settings()
    if not cfg.smtp_host:
        raise MailNotConfiguredError("AGNOHIRE_SMTP_HOST is not configured")
    return SmtpConfig(
        host=cfg.smtp_host,
        port=cfg.smtp_port,
        security="starttls" if cfg.smtp_starttls else "none",
        mail_from=cfg.mail_from,
        username=cfg.smtp_username,
        password=cfg.smtp_password.get_secret_value() if cfg.smtp_password else None,
        source="environment",
    )


class SmtpSender:
    def __init__(self, config: SmtpConfig | None = None) -> None:
        # No config: the environment's (what the first version of the worker always used).
        self._config = config or config_from_settings()

    def send(self, message: EmailMessage) -> None:
        cfg = self._config
        # The configured sender address is authoritative: a relay rejects a From it does not own.
        del message["From"]
        message["From"] = cfg.mail_from
        try:
            smtp = self._connect()
            with smtp:
                if cfg.security == "starttls":
                    smtp.starttls(context=ssl.create_default_context())
                if cfg.username and cfg.password:
                    smtp.login(cfg.username, cfg.password)
                smtp.send_message(message)
        except (smtplib.SMTPException, OSError) as exc:
            # The exception text can include the server's reply; keep only its type.
            raise MailDeliveryError(type(exc).__name__) from None

    def _connect(self) -> smtplib.SMTP:
        cfg = self._config
        if cfg.security == "ssl":
            return smtplib.SMTP_SSL(
                cfg.host,
                cfg.port,
                timeout=SMTP_TIMEOUT_SECONDS,
                context=ssl.create_default_context(),
            )
        return smtplib.SMTP(cfg.host, cfg.port, timeout=SMTP_TIMEOUT_SECONDS)


def get_sender() -> MailSender:
    """The sender for one job: portal settings first, then the environment (mail/config.py)."""
    from app.mail.config import resolve_smtp_config

    return SmtpSender(resolve_smtp_config())


def build_invitation_message(
    *, to: str, link: str, expires_at: datetime, sender: str | None = None
) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender or get_settings().mail_from
    message["To"] = to
    message["Subject"] = "You have been invited to AgnoHire LMS"
    expires = expires_at.strftime("%Y-%m-%d %H:%M UTC")
    message.set_content(
        "You have been invited to AgnoHire LMS.\n\n"
        f"Open this link to accept the invitation (it expires {expires}):\n{link}\n\n"
        "If you were not expecting this, you can ignore this email.\n"
    )
    return message


def build_password_reset_otp_message(
    *, to: str, otp: str, expires_minutes: int = 10, sender: str | None = None
) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender or get_settings().mail_from
    message["To"] = to
    message["Subject"] = "Your Password Reset Code - AgnoHire LMS"
    message.set_content(
        f"Your password reset verification code is:\n\n"
        f"  {otp}\n\n"
        f"This code will expire in {expires_minutes} minutes.\n\n"
        "If you did not request a password reset, "
        "please ignore this email or contact security immediately.\n"
    )
    return message

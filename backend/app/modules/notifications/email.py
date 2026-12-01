"""SMTP delivery (stdlib ``smtplib`` in a worker thread; no extra dependency).

Sending never raises into the caller: each message reports success/failure so a mail outage
cannot fail (or roll back) the business operation that triggered it. Message bodies are never
logged because they can contain a temporary password.
"""

import asyncio
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr

import structlog

from app.modules.notifications.smtp_config import SmtpConfig, assert_public_target

log = structlog.get_logger(__name__)


@dataclass(frozen=True)
class OutgoingEmail:
    to: str
    subject: str
    text: str
    html: str | None = None


def _one_line(value: str) -> str:
    return " ".join(value.split())  # no CR/LF: blocks header injection through names


def build_message(config: SmtpConfig, mail: OutgoingEmail) -> EmailMessage:
    message = EmailMessage()
    name, address = _one_line(config.from_name), _one_line(config.from_address)
    message["From"] = formataddr((name, address)) if name else address
    message["To"] = _one_line(mail.to)
    message["Subject"] = _one_line(mail.subject)
    message["X-Auto-Response-Suppress"] = "All"
    message.set_content(mail.text)
    if mail.html:
        message.add_alternative(mail.html, subtype="html")
    return message


def _connect(config: SmtpConfig) -> smtplib.SMTP:
    if config.security == "ssl":
        client: smtplib.SMTP = smtplib.SMTP_SSL(
            config.host, config.port, timeout=config.timeout, context=ssl.create_default_context()
        )
    else:
        client = smtplib.SMTP(config.host, config.port, timeout=config.timeout)
        if config.security == "starttls":
            client.starttls(context=ssl.create_default_context())
    if config.username and config.password:
        client.login(config.username, config.password)
    return client


def _describe(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"[:300]


def _send_sync(
    config: SmtpConfig, mails: list[OutgoingEmail], enforce_public: bool
) -> list[str | None]:
    """Per-message error text (``None`` = delivered). Reuses one connection."""
    results: list[str | None] = ["not attempted"] * len(mails)
    client: smtplib.SMTP | None = None
    try:
        if enforce_public:
            assert_public_target(config.host, config.port)
        for index, mail in enumerate(mails):
            try:
                if client is None:
                    client = _connect(config)
                client.send_message(build_message(config, mail))
                results[index] = None
            except (smtplib.SMTPException, OSError, ValueError) as exc:
                # Only the error class is logged: keeps addresses and credentials out of logs.
                log.warning("email.send_failed", error=type(exc).__name__, index=index)
                results[index] = _describe(exc)
                if client is not None:
                    try:
                        client.close()
                    except OSError:
                        pass
                    client = None  # reconnect for the next message
    except ValueError as exc:
        results = [_describe(exc)] * len(mails)
    finally:
        if client is not None:
            try:
                client.quit()
            except (smtplib.SMTPException, OSError):
                pass
    return results


async def send_emails_detailed(
    config: SmtpConfig | None, mails: list[OutgoingEmail], *, enforce_public: bool = False
) -> list[str | None]:
    if not mails:
        return []
    if config is None:
        return ["Email is not configured"] * len(mails)
    return await asyncio.to_thread(_send_sync, config, mails, enforce_public)


async def send_emails(
    config: SmtpConfig | None, mails: list[OutgoingEmail], *, enforce_public: bool = False
) -> list[bool]:
    """Send over one SMTP connection. All ``False`` when email is not configured."""
    errors = await send_emails_detailed(config, mails, enforce_public=enforce_public)
    return [e is None for e in errors]

# ruff: noqa: E501
"""The first administrator's invitation e-mail, sent from the console.

The LMS issues the single-use token and hands it to the console over the signed internal link; the
console sends the e-mail with the SMTP settings saved in the Notification Management module (or the
environment's, see `mail/config.py`). The link points at the INSTITUTION app (port 5173), because the
administrator signs in and manages the institution there, never on the Super Admin console.

The token goes straight into the message and nowhere else: no queue, no log, no database row. If the
mail server refuses the message the invitation still exists, the caller reports `email_queued: false`,
and "resend" (which issues a fresh token) is the recovery.
"""

from datetime import datetime
from email.message import EmailMessage
from urllib.parse import quote

from app.core.config import get_settings
from app.mail.config import resolve_smtp_config
from app.mail.sender import MailDeliveryError, MailNotConfiguredError, SmtpSender


def accept_url(slug: str, token: str) -> str:
    """`?tenant=` lets the development proxy (one fixed slug) pick the institution; production
    resolves it from the host. The token sits in the fragment: browsers never send it to a server."""
    base = get_settings().institution_accept_url.rstrip("/")
    return f"{base}?tenant={quote(slug)}#token={token}"


def build_message(
    *,
    to: str,
    full_name: str,
    organization: str,
    link: str,
    expires_at: datetime,
    sender: str,
) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = to
    message["Subject"] = f"You have been invited to set up {organization} on AgnoHire LMS"
    expires = expires_at.strftime("%Y-%m-%d %H:%M UTC")
    message.set_content(
        f"Hello {full_name},\n\n"
        f"{organization} has been created on AgnoHire LMS and you are its first administrator.\n\n"
        f"Open this link to choose your password and set up your institution "
        f"(it expires {expires}):\n{link}\n\n"
        "If you were not expecting this, you can ignore this email.\n"
    )
    return message


def send_admin_invitation(
    *,
    to: str,
    full_name: str,
    organization: str,
    slug: str,
    token: str,
    expires_at: datetime,
) -> bool:
    """True when the mail server accepted the message. Never raises for a delivery problem."""
    try:
        config = resolve_smtp_config()
        message = build_message(
            to=to,
            full_name=full_name,
            organization=organization,
            link=accept_url(slug, token),
            expires_at=expires_at,
            sender=config.mail_from,
        )
        SmtpSender(config).send(message)
    except (MailNotConfiguredError, MailDeliveryError):
        return False
    return True

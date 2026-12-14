"""Email delivery settings for Notification Management (ADR-0041).

Runs on the platform database role; every function takes the `PlatformActor` that
`require_platform_permission` produced. The SMTP password is encrypted before it touches the
database and is never returned, logged or audited: callers only learn whether one is set.

Audit events carry no host, username, address or password: only `outcome`.
"""

from email.message import EmailMessage
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.audit.writer import AuditEvent, write_audit_event
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.secret_box import encrypt_secret, encryption_available
from app.database.platform import platform_session
from app.mail.config import portal_smtp_config
from app.mail.sender import (
    MailDeliveryError,
    MailNotConfiguredError,
    Security,
    SmtpConfig,
    SmtpSender,
    config_from_settings,
)
from app.mail.targets import LOCAL_ENVIRONMENTS, LOCAL_ONLY_PORTS, target_problem
from app.platform_admin.actor import PlatformActor

_ROW = text(
    "SELECT host, port, security, username, password_encrypted, mail_from, version, updated_at"
    " FROM email_settings"
)
_LOCK = text("SELECT version, password_encrypted FROM email_settings FOR UPDATE")
_UPSERT_NEW = text(
    "INSERT INTO email_settings (host, port, security, username, password_encrypted, mail_from,"
    " created_by, updated_by) VALUES (:host, :port, :security, :username, :password, :mail_from,"
    " :actor, :actor)"
)
_UPDATE = text(
    "UPDATE email_settings SET host = :host, port = :port, security = :security,"
    " username = :username, password_encrypted = :password, mail_from = :mail_from,"
    " updated_by = :actor"
)
_ACTOR_EMAIL = text(
    "SELECT email FROM users WHERE id = :id AND account_type = 'PLATFORM' AND deleted_at IS NULL"
)

# smtplib / socket exception type names -> a short, safe reason shown to the administrator.
_CATEGORIES = {
    "SMTPAuthenticationError": "login_refused",
    "SMTPNotSupportedError": "login_or_tls_not_supported",
    "SMTPSenderRefused": "sender_refused",
    "SMTPRecipientsRefused": "recipient_refused",
    "SMTPDataError": "message_refused",
    "SSLError": "tls_failed",
    "SSLCertVerificationError": "tls_failed",
    "SMTPServerDisconnected": "connection_failed",
    "SMTPConnectError": "connection_failed",
    "ConnectionRefusedError": "connection_failed",
    "ConnectionResetError": "connection_failed",
    "TimeoutError": "connection_failed",
    "gaierror": "host_not_found",
    "OSError": "connection_failed",
}


def delivery_category(error_type: str) -> str:
    return _CATEGORIES.get(error_type, "delivery_failed")


def _invalid(field: str, message: str) -> AppError:
    return AppError(
        422,
        "VALIDATION_ERROR",
        "Request validation failed",
        [{"field": field, "location": "body", "message": message}],
    )


def describe(actor: PlatformActor) -> dict[str, Any]:
    """What mail currently uses. Never contains a password, only whether one is set."""
    with platform_session() as session:
        row = session.execute(_ROW).first()
    base: dict[str, Any] = {"encryption_available": encryption_available()}
    if row is not None:
        return {
            **base,
            "source": "portal",
            "host": row.host,
            "port": row.port,
            "security": row.security,
            "username": row.username,
            "password_set": row.password_encrypted is not None,
            "mail_from": row.mail_from,
            "version": row.version,
            "updated_at": row.updated_at,
        }
    try:
        env = config_from_settings()
    except MailNotConfiguredError:
        return {
            **base,
            "source": "none",
            "host": None,
            "port": None,
            "security": None,
            "username": None,
            "password_set": False,
            "mail_from": None,
            "version": None,
            "updated_at": None,
        }
    return {
        **base,
        "source": "environment",
        "host": env.host,
        "port": env.port,
        "security": env.security,
        "username": env.username,
        "password_set": env.password is not None,
        "mail_from": env.mail_from,
        "version": None,
        "updated_at": None,
    }


def save(
    actor: PlatformActor,
    *,
    host: str,
    port: int,
    security: Security,
    username: str | None,
    password: str | None,
    mail_from: str,
    version: int | None,
    request_id: str | None = None,
) -> None:
    """Create or change the portal settings. `password` None keeps the stored one."""
    environment = get_settings().environment
    if port in LOCAL_ONLY_PORTS and environment not in LOCAL_ENVIRONMENTS:
        raise _invalid("port", "Use 25, 465, 587 or 2525.")
    problem = target_problem(host, port)
    if problem == "port_not_allowed":
        raise _invalid("port", "Use 25, 465, 587 or 2525.")
    if problem == "address_not_allowed":
        raise _invalid("host", "This address cannot be used as a mail server.")
    if username and security == "none" and environment not in LOCAL_ENVIRONMENTS:
        raise _invalid("security", "Use STARTTLS or SSL when signing in to the mail server.")
    if password is not None and not encryption_available():
        raise AppError(
            409,
            "ENCRYPTION_NOT_CONFIGURED",
            "The server has no valid encryption key, so a password cannot be saved",
        )

    try:
        with platform_session() as session:
            current = session.execute(_LOCK).first()
            if current is None and version is not None:
                raise AppError(409, "VERSION_CONFLICT", "The settings were removed; reload")
            if current is not None and version != current.version:
                raise AppError(409, "VERSION_CONFLICT", "The settings changed; reload")
            if not username:
                stored_password = None  # no login: nothing to keep
            elif password is not None:
                stored_password = encrypt_secret(password)
            elif current is not None and current.password_encrypted:
                stored_password = current.password_encrypted
            else:
                raise _invalid("password", "Enter the password for this username.")
            params = {
                "host": host.lower(),
                "port": port,
                "security": security,
                "username": username or None,
                "password": stored_password,
                "mail_from": mail_from,
                "actor": actor.user_id,
            }
            session.execute(_UPSERT_NEW if current is None else _UPDATE, params)
            write_audit_event(
                session,
                AuditEvent(
                    action="email_settings.updated",
                    resource_type="email_settings",
                    actor_user_id=actor.user_id,
                    request_id=request_id,
                    after_values={"outcome": "created" if current is None else "updated"},
                ),
            )
    except IntegrityError as exc:
        # Two first saves at once: the other one won (singleton primary key).
        raise AppError(409, "VERSION_CONFLICT", "The settings changed; reload") from exc


def reset(actor: PlatformActor, *, request_id: str | None = None) -> None:
    """Forget the portal settings: mail goes back to the environment's."""
    with platform_session() as session:
        deleted = session.execute(text("DELETE FROM email_settings"))
        if deleted.rowcount == 0:  # type: ignore[attr-defined]
            raise AppError(404, "EMAIL_SETTINGS_NOT_FOUND", "No saved email settings")
        write_audit_event(
            session,
            AuditEvent(
                action="email_settings.reset",
                resource_type="email_settings",
                actor_user_id=actor.user_id,
                request_id=request_id,
            ),
        )


def _resolve_for_test() -> SmtpConfig:
    try:
        return portal_smtp_config() or config_from_settings()
    except MailNotConfiguredError:
        raise AppError(
            409,
            "EMAIL_NOT_CONFIGURED",
            "Email delivery is not configured, or its saved settings cannot be used",
        ) from None


def send_test(actor: PlatformActor, *, request_id: str | None = None) -> str:
    """Send a test message to the actor's OWN address with the settings mail currently uses.

    Returns where the settings came from ("portal" or "environment"). The recipient is never
    chosen by the caller, so the button cannot be used to send mail to anyone else.
    """
    config = _resolve_for_test()
    with platform_session() as session:
        row = session.execute(_ACTOR_EMAIL, {"id": actor.user_id}).first()
    if row is None:
        raise AppError(404, "USER_NOT_FOUND", "User not found")
    message = EmailMessage()
    message["To"] = row.email
    message["Subject"] = "AgnoHire LMS test email"
    message.set_content(
        "This is a test message from AgnoHire LMS.\n\n"
        "If you can read it, email delivery is working.\n"
    )
    failure: str | None = None
    try:
        SmtpSender(config).send(message)
    except MailDeliveryError as exc:
        failure = delivery_category(str(exc))
    with platform_session() as session:
        write_audit_event(
            session,
            AuditEvent(
                action="email_settings.test_sent",
                resource_type="email_settings",
                actor_user_id=actor.user_id,
                request_id=request_id,
                after_values={"outcome": failure or "sent"},
            ),
        )
    if failure:
        raise AppError(
            502,
            "EMAIL_TEST_FAILED",
            "The test email could not be sent",
            [{"reason": failure}],
        )
    return config.source

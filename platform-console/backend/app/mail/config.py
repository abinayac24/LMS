"""Which SMTP settings the worker uses for a job (ADR-0041).

Settings saved from the portal win; the environment (`AGNOHIRE_SMTP_*`) is the fallback, which is
what keeps local development working against Mailpit with nothing saved. Resolution happens per
job, so a change in the portal applies to the next email without restarting the worker.

Every failure here is MailNotConfiguredError, which the job retries: a missing key, a password the
current keys cannot read and a target that is no longer allowed all heal when someone fixes them.
The error text never carries a key, token or password.
"""

from sqlalchemy import text

from app.core.secret_box import (
    SecretDecryptError,
    SecretKeyMissingError,
    decrypt_secret,
)
from app.database.platform import platform_session
from app.mail.sender import (
    MailNotConfiguredError,
    Security,
    SmtpConfig,
    config_from_settings,
)
from app.mail.targets import target_problem

_PORTAL_ROW = text(
    "SELECT host, port, security, username, password_encrypted, mail_from FROM email_settings"
)


def portal_smtp_config() -> SmtpConfig | None:
    """The settings saved in the portal, or None when nothing was saved."""
    with platform_session() as session:
        row = session.execute(_PORTAL_ROW).first()
    if row is None:
        return None
    password: str | None = None
    if row.password_encrypted:
        try:
            password = decrypt_secret(row.password_encrypted)
        except (SecretKeyMissingError, SecretDecryptError):
            raise MailNotConfiguredError("portal_password_unreadable") from None
    if target_problem(row.host, row.port):
        raise MailNotConfiguredError("portal_target_not_allowed")
    security: Security = row.security
    return SmtpConfig(
        host=row.host,
        port=row.port,
        security=security,
        mail_from=row.mail_from,
        username=row.username,
        password=password,
        source="portal",
    )


def resolve_smtp_config() -> SmtpConfig:
    return portal_smtp_config() or config_from_settings()

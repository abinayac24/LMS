"""Application configuration. All values come from the environment (AGNOHIRE_*)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> repository root
_REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_REPO_ROOT / ".env",
        env_prefix="AGNOHIRE_",
        extra="ignore",
    )

    environment: Literal["local", "test", "staging", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    docs_enabled: bool = True

    # Required: no defaults, so a missing value fails fast at startup.
    # database_url is the NON-superuser application role (subject to RLS).
    database_url: str
    redis_url: str
    # Migration role (Alembic only) and platform role (provisioning/metadata services only).
    # Optional so the API can boot without them; the code that needs one fails loudly.
    migration_database_url: str | None = None
    platform_database_url: str | None = None
    # Auth role (login, refresh, invitation accept; ADR-0023). The code that needs it fails loudly.
    auth_database_url: str | None = None

    health_check_timeout_seconds: float = Field(default=2.0, gt=0)
    # Opening a database connection. The database may be a remote server, so this is much
    # longer than the health check's budget; a too-short value turned a slow connect into
    # a failed payment start.
    database_connect_timeout_seconds: float = Field(default=10.0, gt=0)
    max_page_size: int = Field(default=100, ge=1)

    # --- Authentication (ADR-0025). Secrets are optional here only so tooling such as Alembic can
    # --- import settings; create_app() refuses to boot the API without a usable JWT key.
    jwt_signing_key: SecretStr | None = None
    jwt_key_id: str = Field(default="k1", min_length=1, max_length=32)
    jwt_issuer: str = Field(default="agnohire-lms", min_length=1)
    # Used by invitations (Step 5); kept separate from the JWT key on purpose.
    invitation_token_key: SecretStr | None = None
    invitation_ttl_hours: int = Field(default=72, ge=1, le=720)
    # First Super Admin (bootstrap command only). The email and name are not secrets. There is
    # deliberately no password setting that is ever USED: the field below exists only so the
    # command can detect a password someone put in the environment and refuse to continue.
    bootstrap_admin_email: str | None = None
    bootstrap_admin_name: str | None = None
    bootstrap_admin_password: SecretStr | None = None
    # Origin of the web app, used to build invitation links. Defaults only in local/test.
    app_base_url: str | None = None
    # --- Link to the LMS (institution side, ports 8000 / 5173). An organization IS an LMS tenant:
    # --- creating, reading, editing, suspending it and setting its campus limit all go through the
    # --- LMS's signed internal API. The secret must equal the LMS's PLATFORM_SERVICE_KEY.
    lms_url: str = "http://agnohire-lms-backend-1:8000"
    lms_service_key: SecretStr | None = None
    lms_timeout_seconds: float = Field(default=20.0, gt=0)
    # Where the first administrator's invitation e-mail points (the institution app). The link gets
    # `?tenant=<slug>#token=<token>` appended; the token never reaches a server log.
    institution_accept_url: str = "http://localhost:5173/accept-invitation"
    access_token_ttl_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_ttl_days: int = Field(default=14, ge=1, le=90)
    # Hard cap on a login family however often it is refreshed.
    session_absolute_ttl_days: int = Field(default=30, ge=1, le=365)
    password_min_length: int = Field(default=8, ge=8, le=64)
    password_max_length: int = Field(default=128, ge=64, le=1024)
    login_max_failed_attempts: int = Field(default=5, ge=3, le=20)
    login_lockout_minutes: int = Field(default=15, ge=1, le=1440)
    # Rate limits: requests allowed per window. Unauthenticated endpoints are limited per client
    # IP (and, for login, per account); tenant routes per organization+workspace+user.
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)
    rate_limit_login_ip: int = Field(default=30, ge=1)
    rate_limit_login_account: int = Field(default=10, ge=1)
    rate_limit_cookie_ip: int = Field(default=60, ge=1)  # refresh and logout
    rate_limit_invitation_ip: int = Field(default=20, ge=1)
    rate_limit_tenant_user: int = Field(default=600, ge=1)
    # Authenticated platform (Super Admin) routes, per user: reads and writes have separate budgets.
    rate_limit_platform_read: int = Field(default=600, ge=1)
    rate_limit_platform_write: int = Field(default=60, ge=1)
    # The "send test email" button (a connection to an admin-supplied host): per user per window.
    rate_limit_email_test: int = Field(default=5, ge=1)
    # Payment velocity guard: this many failed or tampered online payments by one institution inside
    # the window pauses online payment STARTS for that institution for the hold time (card testing).
    payment_failure_threshold: int = Field(default=5, ge=2, le=100)
    payment_failure_window_seconds: int = Field(default=600, ge=60, le=86400)
    payment_hold_seconds: int = Field(default=1800, ge=60, le=86400)
    idempotency_ttl_seconds: int = Field(default=86400, ge=60, le=604800)
    # At most one denied-access audit event per (user, reason, target) in this many seconds.
    denied_audit_window_seconds: int = Field(default=60, ge=1, le=3600)
    # Outgoing mail (invitation emails). No host means mail is not configured and the worker
    # keeps jobs for retry instead of dropping them. Local development uses Mailpit.
    smtp_host: str | None = None
    smtp_port: int = Field(default=1025, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_starttls: bool = False
    mail_from: str = "no-reply@agnohire.local"
    # Key(s) that encrypt secrets stored in the database (the SMTP password saved from the portal,
    # ADR-0041): url-safe base64 Fernet keys, comma-separated. The FIRST key encrypts; every key
    # can decrypt, so a key is rotated by putting the new one first. Unset: saving a password is
    # refused (everything else keeps working).
    settings_encryption_key: SecretStr | None = None
    # Ed25519 private key (32 raw bytes, url-safe base64) that signs exported license files
    # (.lic / JWT). Unset: license export answers 503; everything else keeps working. Generate one
    # with `python -m scripts.generate_license_key`.
    license_signing_key: SecretStr | None = None
    # Worker: attempts per job before it is parked in the dead list, and the retry delay.
    email_max_attempts: int = Field(default=5, ge=1, le=20)
    email_retry_seconds: int = Field(default=30, ge=1, le=3600)
    # Refresh-token cookie. Browsers treat http://localhost as a secure context, so Secure stays on.
    cookie_secure: bool = True
    # Comma-separated browser origins allowed on the cookie endpoints (CSRF Origin check).
    allowed_origins: str | None = None

    @field_validator(
        "jwt_signing_key",
        "invitation_token_key",
        "auth_database_url",
        "allowed_origins",
        "smtp_host",
        "smtp_username",
        "smtp_password",
        "settings_encryption_key",
        "license_signing_key",
        "bootstrap_admin_email",
        "bootstrap_admin_name",
        "bootstrap_admin_password",
        "app_base_url",
        "lms_service_key",
        mode="before",
    )
    @classmethod
    def _blank_means_unset(cls, value: object) -> object:
        """Compose passes `VAR: ${VAR:-}`, so an unset variable arrives as an empty string."""
        return None if isinstance(value, str) and not value.strip() else value

    @property
    def invitation_link_base(self) -> str:
        """Where invitation links point. Only local/test have a default."""
        configured = (self.app_base_url or "").strip().rstrip("/")
        if configured:
            return configured
        if self.environment in ("local", "test"):
            return "http://localhost:5172"
        raise RuntimeError("AGNOHIRE_APP_BASE_URL must be set outside local/test environments")

    @property
    def cors_allowed_origins(self) -> frozenset[str]:
        """Origins that may call cookie endpoints. Only local/test have a default."""
        origins = [o.strip().rstrip("/") for o in (self.allowed_origins or "").split(",")]
        if any(origins):
            return frozenset(o for o in origins if o)
        if self.environment in ("local", "test"):
            return frozenset({"http://localhost:5172"})
        raise RuntimeError("AGNOHIRE_ALLOWED_ORIGINS must be set outside local/test environments")


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values are read from the environment

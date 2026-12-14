"""Centralized application configuration.

All environment access goes through ``Settings``. Missing required values raise at
startup (fail fast), and production mode rejects placeholder/insecure values.
"""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

PLACEHOLDER_PREFIXES = ("change-me", "changeme", "placeholder", "secret", "example")
MIN_SECRET_LENGTH = 32


def _is_placeholder(value: str) -> bool:
    lowered = value.strip().lower()
    return lowered.startswith(PLACEHOLDER_PREFIXES) or len(value) < MIN_SECRET_LENGTH


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application ---
    env: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "AgnoHire Institution LMS"
    api_prefix: str = "/api/v1"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    enable_docs: bool | None = None  # default: on outside production

    # --- Database (runtime role lms_app; no BYPASSRLS) ---
    database_url: SecretStr  # required
    migration_database_url: SecretStr | None = None  # lms_owner; used by Alembic later
    db_pool_size: int = Field(default=10, ge=1)
    db_max_overflow: int = Field(default=10, ge=0)

    # --- Redis ---
    redis_url: str  # required

    # --- JWT / sessions (used by the auth phase) ---
    jwt_access_secret: SecretStr
    jwt_refresh_secret: SecretStr
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_ttl_min: int = Field(default=15, ge=1)
    refresh_ttl_days: int = Field(default=7, ge=1)
    jwt_issuer: str = "agnohire-lms"
    jwt_audience: str = "agnohire-lms-api"
    invitation_ttl_hours: int = Field(default=72, ge=1, le=720)
    cookie_secure: bool = False
    cookie_domain: str | None = None
    refresh_cookie_name: str = "lms_refresh"
    # The Student Portal is a separate origin on the same host in development (another port) and
    # browsers share cookies across ports, so it gets its own refresh cookie.
    student_refresh_cookie_name: str = "lms_refresh_student"
    # How long a generated student password may wait in the (encrypted) delivery queue.
    student_credential_ttl_hours: int = Field(default=72, ge=1, le=720)
    # A just-rotated refresh token reused within this window (parallel tabs) is rejected
    # without revoking the family; reuse after it is treated as token theft.
    refresh_reuse_grace_seconds: int = Field(default=10, ge=0)
    lockout_max_attempts: int = Field(default=5, ge=1)
    lockout_minutes: int = Field(default=15, ge=1)
    permission_cache_ttl_seconds: int = Field(default=60, ge=1)

    # --- Outgoing email (account credentials). Disabled when SMTP_HOST is unset. ---
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_starttls: bool = True  # upgrade a plain connection; ignored with smtp_use_ssl
    smtp_use_ssl: bool = False  # implicit TLS (port 465)
    smtp_timeout_seconds: int = Field(default=15, ge=1)
    mail_from: str = "AgnoHire LMS <no-reply@lms.localhost>"
    # Where the email links to. "{slug}" is replaced with the institution slug.
    login_url_template: str = "http://localhost:5173/login"
    # Shared secret of the Super Admin console's server-to-server link (/api/v1/internal/console/*).
    # Empty = the link is disabled (every call is refused with 503). At least 32 characters.
    platform_service_key: SecretStr | None = None
    # The Super Admin console API, called with the SAME key, for the "My plan" page only.
    console_url: str = "http://agnohire-lms-platform-api-1:8000"
    console_timeout_seconds: float = Field(default=8.0, gt=0)
    # Payment calls (start, confirm, state) do real work on the console (ask Razorpay, write the invoice,
    # apply the plan) so they get a longer limit. Giving up early would show "failed" for a payment that
    # then settles anyway.
    console_payment_timeout_seconds: float = Field(default=90.0, gt=0)
    # Student invitations link to the Student Portal (separate origin). "{slug}" is supported.
    student_login_url_template: str = "https://localhost:8443/login"

    # --- Object storage (logos, exports later). Development uses a local directory; production
    # uses an S3-compatible bucket through an adapter that is not built yet (see core/storage.py).
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_root: str = "./var/storage"
    storage_s3_endpoint: str | None = None  # e.g. MinIO / R2; unset = AWS
    storage_s3_bucket: str | None = None
    storage_s3_region: str | None = None

    # --- LMS learning resources (Sprint 1C). Uploads arrive in parts through the API (bounded
    # request size); limits are per file category and enforced while streaming.
    lms_max_document_mb: int = Field(default=50, ge=1, le=2048)
    lms_max_video_mb: int = Field(default=500, ge=1, le=4096)
    lms_upload_part_mb: int = Field(default=8, ge=1, le=64)
    import_max_package_mb: int = Field(default=200, ge=1, le=4096)  # content-import ZIP packages
    # ZIP safety limits applied when a package is inspected and extracted (Phase 2 step 2).
    import_max_entries: int = Field(default=2000, ge=1, le=20000)
    import_max_file_mb: int = Field(default=100, ge=1, le=2048)
    import_max_total_mb: int = Field(default=1024, ge=1, le=16384)
    import_max_ratio: int = Field(default=100, ge=1, le=1000)  # uncompressed : compressed
    # Lifetime of the signed URL used by <video>/<img>/download links (re-authorised on every use).
    lms_file_url_ttl_seconds: int = Field(default=300, ge=30, le=600)

    # Key for secrets stored in the database (per-institution SMTP passwords). A Fernet key; when
    # unset it is derived from JWT_REFRESH_SECRET (rotating that secret then invalidates them).
    settings_encryption_key: SecretStr | None = None

    # --- CORS ---
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # --- Tenancy ---
    base_domain: str = "lms.localhost"
    dev_tenant_header_enabled: bool = False

    # --- Rate limiting / proxy ---
    rate_limit_auth_per_min: int = Field(default=10, ge=1)
    rate_limit_window_seconds: int = Field(default=60, ge=1)
    # Writes per user per window (create / update / transition / settings); generous on purpose.
    rate_limit_write_per_min: int = Field(default=600, ge=1)
    # Online payments, per user per window (an institution gets 3x across all its users).
    rate_limit_payment_start_per_min: int = Field(default=10, ge=1)  # pay an invoice / Buy now
    rate_limit_payment_verify_per_min: int = Field(default=20, ge=1)  # confirm a payment
    rate_limit_payment_read_per_min: int = Field(default=90, ge=1)  # order summary + status polling
    # Strict-Transport-Security max-age in seconds; 0 = header not sent. Leave 0 in development so
    # temporary hostnames and LAN addresses never get a long-lived HSTS policy.
    hsts_max_age_seconds: int = Field(default=0, ge=0)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if value is None or value == "":
            return []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator(
        "smtp_host", "smtp_username", "smtp_password", "settings_encryption_key", mode="before"
    )
    @classmethod
    def _empty_smtp_is_none(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("cookie_domain", mode="before")
    @classmethod
    def _empty_domain_is_none(cls, value: object) -> object:
        return None if value == "" else value

    @model_validator(mode="after")
    def _validate_environment(self) -> "Settings":
        if self.jwt_access_secret.get_secret_value() == self.jwt_refresh_secret.get_secret_value():
            raise ValueError("JWT access and refresh secrets must differ")

        if self.env == "production":
            problems: list[str] = []
            for name in ("jwt_access_secret", "jwt_refresh_secret"):
                if _is_placeholder(getattr(self, name).get_secret_value()):
                    problems.append(
                        f"{name} is a placeholder or shorter than {MIN_SECRET_LENGTH} characters"
                    )
            if not self.cookie_secure:
                problems.append("COOKIE_SECURE must be true in production")
            if self.dev_tenant_header_enabled:
                problems.append("DEV_TENANT_HEADER_ENABLED must be false in production")
            if "*" in self.cors_origins:
                problems.append("CORS_ORIGINS must not contain '*' in production")
            if problems:
                raise ValueError("Insecure production configuration: " + "; ".join(problems))
        return self

    @property
    def email_enabled(self) -> bool:
        return self.smtp_host is not None

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def docs_enabled(self) -> bool:
        return self.enable_docs if self.enable_docs is not None else not self.is_production


@lru_cache
def get_settings() -> Settings:
    return Settings()  # required fields come from the environment

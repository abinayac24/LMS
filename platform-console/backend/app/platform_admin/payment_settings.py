# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Online-payment settings (Phase 8b-2): who we are on Razorpay and whether payments are switched on.

* One row. The key SECRET and the WEBHOOK secret are encrypted with `core/secret_box.py` before they
  reach the database and are write-only: never returned, logged or audited. Callers only learn
  whether each one is set.
* Test and live keys cannot be mixed: a `rzp_test_` key id only works in test mode and `rzp_live_`
  only in live mode, so a mode switch can never charge real money with a test setup by accident.
* Switching on needs a key id, both secrets and at least one currency.
"""

import re
from typing import Any

from sqlalchemy import text

from app.audit.writer import AuditEvent, write_audit_event
from app.core.exceptions import AppError
from app.core.secret_box import (
    SecretDecryptError,
    SecretKeyMissingError,
    decrypt_secret,
    encrypt_secret,
    encryption_available,
)
from app.database.platform import platform_session
from app.platform_admin import payments_gateway
from app.platform_admin.actor import PlatformActor
from app.platform_admin.payments_gateway import Credentials

_ROW = text(
    "SELECT mode, enabled, key_id, key_secret_encrypted, webhook_secret_encrypted, currencies,"
    " block_when_overdue, updated_at FROM payment_gateway_settings"
)
_KEY_ID = re.compile(r"^rzp_(test|live)_[A-Za-z0-9]{6,}$")


def key_matches_mode(key_id: str, mode: str) -> bool:
    """A test key id only with test mode, a live key id only with live mode."""
    found = _KEY_ID.match(key_id)
    return bool(found) and found.group(1) == mode  # type: ignore[union-attr]


def _view(row: Any) -> dict[str, Any]:
    if row is None:
        return {
            "mode": "test", "enabled": False, "key_id": None, "key_secret_set": False,
            "webhook_secret_set": False, "currencies": [], "block_when_overdue": True,
            "encryption_available": encryption_available(), "updated_at": None,
        }  # fmt: skip
    return {
        "mode": row.mode,
        "enabled": bool(row.enabled),
        "key_id": row.key_id,
        "key_secret_set": bool(row.key_secret_encrypted),
        "webhook_secret_set": bool(row.webhook_secret_encrypted),
        "currencies": list(row.currencies or []),
        "block_when_overdue": bool(row.block_when_overdue),
        "encryption_available": encryption_available(),
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def get_settings() -> dict[str, Any]:
    with platform_session() as session:
        return _view(session.execute(_ROW).first())


def save_settings(
    actor: PlatformActor, *, mode: str, enabled: bool, key_id: str | None,
    key_secret: str | None, webhook_secret: str | None, currencies: list[str],
    block_when_overdue: bool, request_ip: str | None, correlation_id: str | None,
) -> dict[str, Any]:  # fmt: skip
    """Save the settings. `key_secret` / `webhook_secret` of None (or empty) keep the stored value."""
    if mode not in ("test", "live"):
        raise AppError(422, "INVALID_MODE", "Mode is test or live")
    codes = sorted({c.strip().upper() for c in currencies if c.strip()})
    if any(len(c) != 3 or not c.isalpha() for c in codes):
        raise AppError(422, "INVALID_CURRENCY", "Use 3-letter currency codes such as INR")
    key_id = (key_id or "").strip() or None
    if key_id is not None and not key_matches_mode(key_id, mode):
        raise AppError(
            422, "KEY_MODE_MISMATCH",
            f"This key id does not belong to {mode} mode. Test keys start with rzp_test_ and live keys with rzp_live_",
        )  # fmt: skip
    if (key_secret or webhook_secret) and not encryption_available():
        raise AppError(
            503,
            "ENCRYPTION_NOT_CONFIGURED",
            "Secrets cannot be stored until the encryption key is set",
        )
    with platform_session() as session:
        current = session.execute(_ROW).first()
        new_secret = encrypt_secret(key_secret.strip()) if key_secret and key_secret.strip() else (current.key_secret_encrypted if current else None)  # fmt: skip
        new_hook = encrypt_secret(webhook_secret.strip()) if webhook_secret and webhook_secret.strip() else (current.webhook_secret_encrypted if current else None)  # fmt: skip
        if enabled:
            missing = [
                label
                for label, ok in (
                    ("key id", key_id), ("key secret", new_secret),
                    ("webhook secret", new_hook), ("a currency", codes),
                )
                if not ok
            ]  # fmt: skip
            if missing:
                raise AppError(
                    422,
                    "GATEWAY_INCOMPLETE",
                    "Before switching on, add: " + ", ".join(missing),
                )
        session.execute(
            text(
                "INSERT INTO payment_gateway_settings (id, mode, enabled, key_id, key_secret_encrypted,"
                " webhook_secret_encrypted, currencies, block_when_overdue, updated_by)"
                " VALUES (true, :mode, :enabled, :key_id, :secret, :hook, :cur, :block, :by)"
                " ON CONFLICT (id) DO UPDATE SET mode = :mode, enabled = :enabled, key_id = :key_id,"
                " key_secret_encrypted = :secret, webhook_secret_encrypted = :hook, currencies = :cur,"
                " block_when_overdue = :block, updated_by = :by, updated_at = now()"
            ),
            {"mode": mode, "enabled": enabled, "key_id": key_id, "secret": new_secret, "hook": new_hook, "cur": codes, "block": block_when_overdue, "by": actor.user_id},
        )  # fmt: skip
        write_audit_event(
            session,
            AuditEvent(
                action="payment_gateway.settings_changed", resource_type="payment_gateway_settings",
                actor_user_id=actor.user_id, request_id=correlation_id, ip_address=request_ip,
                after_values={"mode": mode, "outcome": "enabled" if enabled else "disabled", "count": len(codes)},
            ),
        )  # fmt: skip
        return _view(session.execute(_ROW).first())


def _load(*, require_enabled: bool) -> tuple[Credentials, list[str], bool]:
    with platform_session() as session:
        row = session.execute(_ROW).first()
    if row is None or not row.key_id or not row.key_secret_encrypted:
        raise AppError(503, "GATEWAY_NOT_CONFIGURED", "Online payments are not set up")
    if require_enabled and not row.enabled:
        raise AppError(503, "GATEWAY_DISABLED", "Online payments are switched off")
    try:
        secret = decrypt_secret(row.key_secret_encrypted)
        hook = (
            decrypt_secret(row.webhook_secret_encrypted) if row.webhook_secret_encrypted else None
        )
    except (SecretKeyMissingError, SecretDecryptError):
        raise AppError(
            503,
            "GATEWAY_SECRET_UNREADABLE",
            "The saved payment secrets cannot be read. Enter them again.",
        ) from None
    return (
        Credentials(key_id=row.key_id, key_secret=secret, webhook_secret=hook, mode=row.mode),
        list(row.currencies or []),
        bool(row.block_when_overdue),
    )


def load_credentials(*, require_enabled: bool = True) -> Credentials:
    return _load(require_enabled=require_enabled)[0]


def enabled_currencies() -> list[str]:
    return _load(require_enabled=True)[1]


def block_when_overdue() -> bool:
    try:
        return _load(require_enabled=False)[2]
    except AppError:
        return True


def check_gateway_connection(
    actor: PlatformActor, *, request_ip: str | None, correlation_id: str | None
) -> dict[str, Any]:
    """Ask Razorpay one harmless question with the saved keys. Records only the outcome."""
    outcome = "failed"
    try:
        payments_gateway.check_connection(load_credentials(require_enabled=False))
        outcome = "ok"
    finally:
        with platform_session() as session:
            write_audit_event(
                session,
                AuditEvent(
                    action="payment_gateway.connection_tested", resource_type="payment_gateway_settings",
                    actor_user_id=actor.user_id, request_id=correlation_id, ip_address=request_ip,
                    after_values={"outcome": outcome},
                ),
            )  # fmt: skip
    return {"ok": True}

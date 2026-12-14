"""Password reset via Cryptographically Secure OTP.

Security & Cryptography Architecture:
1. CSPRNG Generation: 6-digit numeric OTP generated via `secrets.choice`.
2. Salted SHA-256 / Constant-Time comparison via `hmac.compare_digest`.
3. Redis key expiry: 10 minutes OTP TTL.
4. Attempt Rate Limiting: max 5 verification attempts allowed before automatic invalidation.
5. Cooldown Throttle: 30 seconds mandatory cooldown between requests.
6. Email dispatch via SMTP worker / direct mail delivery.
7. Atomic update of password credentials with Argon2id and revocation of active sessions.
"""

import contextlib
import hashlib
import hmac
import json
import secrets
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.audit.writer import AuditEvent, write_audit_event
from app.auth.passwords import hash_password
from app.auth.policy import password_violations
from app.core.exceptions import AppError
from app.core.redis_client import get_redis
from app.database.auth import AuthContext, auth_session
from app.mail.sender import (
    MailDeliveryError,
    MailNotConfiguredError,
    build_password_reset_otp_message,
    get_sender,
)

OTP_TTL_SECONDS = 600  # 10 minutes
COOLDOWN_SECONDS = 30  # 30 seconds
MAX_ATTEMPTS = 5

_USER_BY_EMAIL = text(
    "SELECT id, email, full_name, status, account_type FROM users"
    " WHERE email = :email AND deleted_at IS NULL"
)
_UPDATE_PASSWORD = text(
    "UPDATE user_credentials SET password_hash = :hash WHERE user_id = :user_id"
)
_REVOKE_SESSIONS = text(
    "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'password_reset'"
    " WHERE user_id = :user_id AND revoked_at IS NULL"
)


def _hash_otp(email: str, otp: str) -> str:
    salt = "agnohire_otp_salt"
    return hashlib.sha256(f"{salt}:{email}:{otp}".encode()).hexdigest()


def request_password_reset_otp(
    email: str, *, ip: str | None = None, request_id: str | None = None
) -> dict[str, Any]:
    normalized_email = email.strip().lower()

    # 1. Existence check
    with auth_session(AuthContext(email=normalized_email)) as session:
        user = session.execute(_USER_BY_EMAIL, {"email": normalized_email}).first()

    if user is None or user.status != "ACTIVE":
        raise AppError(404, "USER_NOT_FOUND", "User email not found")

    client = get_redis()
    cooldown_key = f"otp_cooldown:{normalized_email}"
    otp_key = f"otp_reset:{normalized_email}"

    # 2. Check 30s cooldown
    ttl = client.ttl(cooldown_key)
    if ttl > 0:
        raise AppError(
            429,
            "TOO_MANY_REQUESTS",
            f"Please wait {ttl} seconds before requesting another code",
            [{"field": "email", "cooldown_remaining": ttl}],
        )

    # 3. Generate 6-digit CSPRNG OTP
    otp = "".join(secrets.choice("0123456789") for _ in range(6))
    otp_hash = _hash_otp(normalized_email, otp)

    # 4. Store in Redis
    payload = json.dumps({"hash": otp_hash, "attempts": 0, "user_id": str(user.id)})
    client.set(otp_key, payload, ex=OTP_TTL_SECONDS)
    client.set(cooldown_key, "1", ex=COOLDOWN_SECONDS)

    # 5. Send Email
    message = build_password_reset_otp_message(to=normalized_email, otp=otp, expires_minutes=10)
    with contextlib.suppress(MailNotConfiguredError, MailDeliveryError):
        get_sender().send(message)

    return {
        "status": "otp_sent",
        "cooldown_seconds": COOLDOWN_SECONDS,
        "expires_in_seconds": OTP_TTL_SECONDS,
    }


def verify_otp_and_reset_password(
    *,
    email: str,
    otp: str,
    new_password: str,
    ip: str | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    normalized_email = email.strip().lower()
    cleaned_otp = otp.strip()

    client = get_redis()
    otp_key = f"otp_reset:{normalized_email}"
    raw_data = client.get(otp_key)

    if not raw_data:
        raise AppError(400, "OTP_EXPIRED", "Verification code has expired or was not requested")

    otp_info = json.loads(raw_data)
    attempts = otp_info.get("attempts", 0) + 1
    user_id = UUID(otp_info["user_id"])

    # Enforce attempt limit
    if attempts > MAX_ATTEMPTS:
        client.delete(otp_key)
        raise AppError(
            429,
            "TOO_MANY_ATTEMPTS",
            "Maximum verification attempts exceeded. Please request a new code.",
        )

    # Constant-time comparison
    computed_hash = _hash_otp(normalized_email, cleaned_otp)
    if not hmac.compare_digest(computed_hash, otp_info["hash"]):
        remaining = MAX_ATTEMPTS - attempts
        otp_info["attempts"] = attempts
        client.set(otp_key, json.dumps(otp_info), ex=client.ttl(otp_key))
        raise AppError(
            400,
            "INVALID_OTP",
            f"Invalid verification code. {remaining} attempt(s) remaining.",
            [{"field": "otp", "attempts_remaining": remaining}],
        )

    # Check Password Policy
    violations = password_violations(new_password, email=normalized_email)
    if violations:
        raise AppError(
            422,
            "WEAK_PASSWORD",
            "Password does not meet the password policy",
            violations,
        )

    # Compute Argon2id hash
    new_hash = hash_password(new_password)

    # Atomic update & session revocation under auth role with user_id in AuthContext
    with auth_session(AuthContext(user_id=user_id, email=normalized_email)) as session:
        session.execute(_UPDATE_PASSWORD, {"user_id": user_id, "hash": new_hash})
        session.execute(_REVOKE_SESSIONS, {"user_id": user_id})

        # Immutable Audit Log using allowed auth audit action
        write_audit_event(
            session,
            AuditEvent(
                action="auth.session_revoked",
                resource_type="user",
                resource_id=user_id,
                actor_user_id=user_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"reason": "password_reset_otp"},
            ),
        )

    # Invalidate OTP on successful use
    client.delete(otp_key)
    client.delete(f"otp_cooldown:{normalized_email}")

    return {"status": "password_reset_success"}

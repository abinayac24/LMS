"""Login, refresh (rotation + reuse detection) and logout, on the auth role (ADR-0023, ADR-0025).

Principles enforced here:
- One uniform failure for login ("Invalid email or password") whatever the cause: unknown email,
  wrong password, locked account, inactive user, or an account of the other surface. A password is
  always verified (a dummy hash for accounts that cannot log in) so timing does not reveal which.
- Every failure outcome that must leave a trace (failure counters, family revocation, audit rows)
  is committed BEFORE the error is raised: raising inside the transaction would roll it back.
- A refresh token is single use. Presenting a USED one is reuse: the whole session is revoked.
- Personal data never goes into audit rows: only the actor's user id and non-personal reason codes.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.auth.passwords import (
    hash_password,
    needs_rehash,
    verify_against_dummy,
    verify_password,
)
from app.auth.tokens import Audience, create_access_token, hash_token, new_refresh_token
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.database.auth import AuthContext, auth_session, bind_auth_user

ACCOUNT_TYPE_FOR_AUDIENCE: dict[Audience, str] = {
    "tenant": "TENANT",
    "platform": "PLATFORM",
}

_SELECT_USER = text("SELECT id, status, account_type FROM users WHERE email = :email")
_SELECT_CREDENTIALS = text(
    "SELECT password_hash, failed_attempts, locked_until FROM user_credentials"
    " WHERE user_id = :user_id FOR UPDATE"
)
_RECORD_FAILURE = text(
    "UPDATE user_credentials SET failed_attempts = :attempts, last_failed_at = now(),"
    " locked_until = :locked_until WHERE user_id = :user_id"
)
_RECORD_SUCCESS = text(
    "UPDATE user_credentials SET failed_attempts = 0, locked_until = NULL,"
    " password_hash = COALESCE(:new_hash, password_hash) WHERE user_id = :user_id"
)
_INSERT_SESSION = text(
    "INSERT INTO auth_sessions (id, user_id, audience, expires_at, ip_address, user_agent)"
    " VALUES (:id, :user_id, :audience, :expires_at, CAST(:ip AS inet), :user_agent)"
)
_INSERT_REFRESH = text(
    "INSERT INTO refresh_tokens (id, session_id, user_id, token_hash, expires_at)"
    " VALUES (:id, :session_id, :user_id, :token_hash, :expires_at)"
)
_SELECT_REFRESH = text(
    "SELECT id, session_id, user_id, expires_at, used_at FROM refresh_tokens"
    " WHERE token_hash = :token_hash FOR UPDATE"
)
_SELECT_SESSION = text(
    "SELECT audience, expires_at, revoked_at FROM auth_sessions WHERE id = :session_id FOR UPDATE"
)
_SELECT_USER_BY_ID = text("SELECT status, account_type FROM users WHERE id = :user_id")
_ROTATE = text("UPDATE refresh_tokens SET used_at = now(), replaced_by = :new_id WHERE id = :id")
_TOUCH_SESSION = text("UPDATE auth_sessions SET last_used_at = now() WHERE id = :session_id")
_REVOKE_SESSION = text(
    "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = :reason"
    " WHERE id = :session_id AND revoked_at IS NULL"
)


@dataclass(frozen=True)
class IssuedTokens:
    user_id: UUID
    session_id: UUID
    access_token: str
    access_expires_at: datetime
    refresh_token: str
    refresh_expires_at: datetime


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _invalid_credentials() -> AppError:
    return AppError(401, "INVALID_CREDENTIALS", "Invalid email or password")


def _invalid_refresh() -> AppError:
    return AppError(401, "INVALID_REFRESH_TOKEN", "Invalid or expired refresh token")


def _revoke(session: Session, session_id: UUID, reason: str) -> None:
    session.execute(_REVOKE_SESSION, {"session_id": session_id, "reason": reason})


def _issue_tokens(
    session: Session,
    *,
    user_id: UUID,
    session_id: UUID,
    audience: Audience,
    session_expires_at: datetime,
    refresh_id: UUID,
    now: datetime,
) -> IssuedTokens:
    """Insert a fresh refresh token for `session_id` and mint the matching access token."""
    settings = get_settings()
    raw = new_refresh_token()
    refresh_expires = min(now + timedelta(days=settings.refresh_token_ttl_days), session_expires_at)
    session.execute(
        _INSERT_REFRESH,
        {
            "id": refresh_id,
            "session_id": session_id,
            "user_id": user_id,
            "token_hash": hash_token(raw),
            "expires_at": refresh_expires,
        },
    )
    access, access_expires = create_access_token(
        user_id=user_id, session_id=session_id, audience=audience, now=now
    )
    return IssuedTokens(
        user_id=user_id,
        session_id=session_id,
        access_token=access,
        access_expires_at=access_expires,
        refresh_token=raw,
        refresh_expires_at=refresh_expires,
    )


def login(
    *,
    email: str,
    password: str,
    audience: Audience,
    ip: str | None,
    user_agent: str | None,
    request_id: str | None,
) -> IssuedTokens:
    settings = get_settings()
    normalized = normalize_email(email)
    now = datetime.now(UTC)
    issued: IssuedTokens | None = None

    with auth_session(AuthContext(email=normalized)) as session:
        user = session.execute(_SELECT_USER, {"email": normalized}).first()
        user_id: UUID | None = user.id if user is not None else None
        eligible = (
            user is not None
            and user.status == "ACTIVE"
            and user.account_type == ACCOUNT_TYPE_FOR_AUDIENCE[audience]
        )
        credentials = None
        if eligible and user_id is not None:
            bind_auth_user(session, user_id)
            credentials = session.execute(_SELECT_CREDENTIALS, {"user_id": user_id}).first()

        locked = (
            credentials is not None
            and credentials.locked_until is not None
            and credentials.locked_until > now
        )
        password_ok = False
        if credentials is None or locked:
            verify_against_dummy(password)  # same cost, so timing does not reveal the cause
        else:
            password_ok = verify_password(credentials.password_hash, password)

        if password_ok and user_id is not None and credentials is not None:
            new_hash: str | None = None
            if needs_rehash(credentials.password_hash):
                new_hash = hash_password(password)  # upgrade stored hash to current parameters
            session.execute(_RECORD_SUCCESS, {"user_id": user_id, "new_hash": new_hash})
            session_id = uuid.uuid4()
            session_expires = now + timedelta(days=settings.session_absolute_ttl_days)
            session.execute(
                _INSERT_SESSION,
                {
                    "id": session_id,
                    "user_id": user_id,
                    "audience": audience,
                    "expires_at": session_expires,
                    "ip": ip,
                    "user_agent": user_agent,
                },
            )
            issued = _issue_tokens(
                session,
                user_id=user_id,
                session_id=session_id,
                audience=audience,
                session_expires_at=session_expires,
                refresh_id=uuid.uuid4(),
                now=now,
            )
            write_audit_event(
                session,
                AuditEvent(
                    action="auth.login_succeeded",
                    resource_type="session",
                    resource_id=session_id,
                    actor_user_id=user_id,
                    request_id=request_id,
                    ip_address=ip,
                    after_values={"audience": audience, "method": "password"},
                ),
            )
        else:
            _record_failed_login(
                session,
                known_user_id=user_id,
                credentials=credentials,
                locked=locked,
                audience=audience,
                ip=ip,
                request_id=request_id,
                now=now,
            )

    # Outside the transaction: failure bookkeeping above is already committed.
    if issued is None:
        raise _invalid_credentials()
    return issued


def _record_failed_login(
    session: Session,
    *,
    known_user_id: UUID | None,
    credentials: Row[Any] | None,
    locked: bool,
    audience: Audience,
    ip: str | None,
    request_id: str | None,
    now: datetime,
) -> None:
    """Count the failure (and lock at the limit) and audit it. `credentials` is only loaded for
    an eligible account, so it being None means unknown/ineligible: nothing to count."""
    settings = get_settings()
    reason = "bad_password"
    if locked:
        reason = "locked"
    elif credentials is None or known_user_id is None:
        reason = "unknown_or_ineligible_account"
    else:
        attempts = int(credentials.failed_attempts) + 1
        locked_until: datetime | None = None
        if attempts >= settings.login_max_failed_attempts:
            locked_until = now + timedelta(minutes=settings.login_lockout_minutes)
            attempts = 0  # the lock is the penalty; counting restarts after it expires
            write_audit_event(
                session,
                AuditEvent(
                    action="auth.account_locked",
                    resource_type="user",
                    resource_id=known_user_id,
                    actor_user_id=known_user_id,
                    request_id=request_id,
                    ip_address=ip,
                    after_values={
                        "audience": audience,
                        "attempts": settings.login_max_failed_attempts,
                    },
                ),
            )
        session.execute(
            _RECORD_FAILURE,
            {
                "user_id": known_user_id,
                "attempts": attempts,
                "locked_until": locked_until,
            },
        )
    write_audit_event(
        session,
        AuditEvent(
            action="auth.login_failed",
            resource_type="session",
            actor_user_id=known_user_id,
            request_id=request_id,
            ip_address=ip,
            after_values={"audience": audience, "reason": reason},
        ),
    )


def refresh(
    *,
    raw_refresh_token: str,
    audience: Audience,
    ip: str | None,
    request_id: str | None,
) -> IssuedTokens:
    token_hash = hash_token(raw_refresh_token)
    now = datetime.now(UTC)
    issued: IssuedTokens | None = None

    with auth_session(AuthContext(refresh_hash=token_hash)) as session:
        token = session.execute(_SELECT_REFRESH, {"token_hash": token_hash}).first()
        if token is not None:
            user_id: UUID = token.user_id
            session_id: UUID = token.session_id
            bind_auth_user(session, user_id)
            family = session.execute(_SELECT_SESSION, {"session_id": session_id}).first()
            account = session.execute(_SELECT_USER_BY_ID, {"user_id": user_id}).first()
            usable = (
                family is not None
                and family.audience == audience
                and family.revoked_at is None
                and family.expires_at > now
            )
            if usable and family is not None and token.used_at is not None:
                # Reuse of a rotated token: assume theft and end the whole session family.
                _revoke(session, session_id, "reuse_detected")
                write_audit_event(
                    session,
                    AuditEvent(
                        action="auth.refresh_reuse_detected",
                        resource_type="session",
                        resource_id=session_id,
                        actor_user_id=user_id,
                        request_id=request_id,
                        ip_address=ip,
                        after_values={"audience": audience},
                    ),
                )
            elif usable and family is not None and token.expires_at > now:
                if (
                    account is None
                    or account.status != "ACTIVE"
                    or account.account_type != ACCOUNT_TYPE_FOR_AUDIENCE[audience]
                ):
                    _revoke(session, session_id, "admin_revoked")  # account no longer allowed
                else:
                    new_id = uuid.uuid4()
                    issued = _issue_tokens(
                        session,
                        user_id=user_id,
                        session_id=session_id,
                        audience=audience,
                        session_expires_at=family.expires_at,
                        refresh_id=new_id,
                        now=now,
                    )
                    session.execute(_ROTATE, {"id": token.id, "new_id": new_id})
                    session.execute(_TOUCH_SESSION, {"session_id": session_id})

    if issued is None:
        raise _invalid_refresh()
    return issued


def logout(
    *,
    raw_refresh_token: str | None,
    audience: Audience,
    ip: str | None,
    request_id: str | None,
) -> None:
    """End the session behind the presented refresh token. Silent for anything else."""
    if not raw_refresh_token:
        return
    token_hash = hash_token(raw_refresh_token)
    with auth_session(AuthContext(refresh_hash=token_hash)) as session:
        token = session.execute(_SELECT_REFRESH, {"token_hash": token_hash}).first()
        if token is None:
            return
        bind_auth_user(session, token.user_id)
        family = session.execute(_SELECT_SESSION, {"session_id": token.session_id}).first()
        if family is None or family.audience != audience or family.revoked_at is not None:
            return
        _revoke(session, token.session_id, "logout")
        write_audit_event(
            session,
            AuditEvent(
                action="auth.logout",
                resource_type="session",
                resource_id=token.session_id,
                actor_user_id=token.user_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"audience": audience},
            ),
        )


def audit_session_revoked(
    *, user_id: UUID, session_id: UUID, ip: str | None, request_id: str | None
) -> None:
    """Record that a user ended one of their own sessions (written on the auth role)."""
    with auth_session(AuthContext()) as session:
        write_audit_event(
            session,
            AuditEvent(
                action="auth.session_revoked",
                resource_type="session",
                resource_id=session_id,
                actor_user_id=user_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"reason": "user_revoked"},
            ),
        )

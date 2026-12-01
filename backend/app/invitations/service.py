"""Invitations: issue (bootstrap), preview and accept for every scope (ADR-0024, ADR-0026).

Accepting works for platform, organization and workspace invitations. A NEW account is created
by `accept_invitation` (password chosen on the accept page); an EXISTING tenant account joins by
`accept_existing_invitation`, which needs the account to be signed in (no password handling and
no second account: ADR-0024). Management (create, resend, revoke, list) lives in
`management.py`, `platform_ops.py` and the routes.

Trust boundaries:
- ISSUING runs on the platform database role, which cannot know who the caller is (ADR-0018). The
  caller must therefore hand over an `InvitationIssuer`, which only trusted code may build: the
  bootstrap command (an operator with server access) or, later, a platform route after its
  permission check. A test pins that nothing else constructs one.
- ACCEPTING runs on the auth role in ONE transaction. Its INSERT policies (migration 0010) only
  allow rows that match the invitation named by the transaction key, so even a bug here cannot
  attach an account to anything but that invitation, with that email.

Enumeration and abuse: every problem with a token (malformed, wrong, expired, used, revoked, wrong
scope, email already taken) gives the same 400, and the response never says whether an account
exists. The password policy is checked even when the token is bad, so a weak password always gets
the same 422 regardless of token validity.
"""

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text
from sqlalchemy.exc import IntegrityError

from app.audit.writer import AuditEvent, write_audit_event
from app.auth.passwords import hash_password
from app.auth.policy import password_violations
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.database.auth import AuthContext, auth_session
from app.database.platform import platform_session
from app.invitations.tokens import (
    derive_token,
    hash_invitation_token,
    invitation_id_of,
    invitation_key,
)

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+$")

_PLATFORM_ROLE = text(
    "SELECT id FROM roles WHERE scope = 'platform' AND code = :code AND deleted_at IS NULL"
)
_EMAIL_TAKEN = text("SELECT 1 FROM users WHERE email = :email AND deleted_at IS NULL")
_INSERT_INVITATION = text(
    "INSERT INTO invitations (id, scope, email, role_id, token_hash, expires_at, invited_by,"
    " last_sent_at) VALUES (:id, 'platform', :email, :role_id, :token_hash, :expires_at,"
    " :invited_by, now())"
)
_PLATFORM_ACCOUNT_EXISTS = text(
    "SELECT 1 FROM users WHERE account_type = 'PLATFORM' AND deleted_at IS NULL LIMIT 1"
)
_REVOKE_PENDING = text(
    "UPDATE invitations SET status = 'REVOKED', revoked_at = now(), updated_by = :updated_by"
    " WHERE scope = 'platform' AND email = :email AND status = 'PENDING' RETURNING id"
)
_LOOKUP = text(
    "SELECT id, scope, organization_id, workspace_id, email, role_id, status, expires_at"
    " FROM invitations WHERE token_hash = :token_hash"
)
_ACCOUNT_TYPE = text("SELECT account_type FROM users WHERE email = :email AND deleted_at IS NULL")
_USER_MATCHES = text(
    "SELECT 1 FROM users WHERE id = :id AND email = :email AND status = 'ACTIVE'"
    " AND account_type = 'TENANT' AND deleted_at IS NULL"
)
_INSERT_ORG_MEMBERSHIP = text(
    "INSERT INTO organization_memberships (organization_id, user_id)"
    " VALUES (:organization_id, :user_id)"
)
_INSERT_WS_MEMBERSHIP = text(
    "INSERT INTO workspace_memberships (organization_id, workspace_id, user_id)"
    " VALUES (:organization_id, :workspace_id, :user_id)"
)
_LOCK = text(
    "SELECT id FROM invitations WHERE id = :id AND status = 'PENDING' AND expires_at > now()"
    " FOR UPDATE"
)
_ACCOUNT_EXISTS = text("SELECT 1 FROM users WHERE email = :email")
_INSERT_USER = text(
    "INSERT INTO users (id, email, full_name, status, account_type)"
    " VALUES (:id, :email, :full_name, 'ACTIVE', :account_type)"
)
_INSERT_CREDENTIALS = text(
    "INSERT INTO user_credentials (user_id, password_hash) VALUES (:user_id, :password_hash)"
)
_INSERT_ASSIGNMENT = text(
    "INSERT INTO role_assignments (user_id, user_account_type, role_id, scope, organization_id,"
    " workspace_id) VALUES (:user_id, :account_type, :role_id, :scope, :organization_id,"
    " :workspace_id)"
)
_MARK_ACCEPTED = text(
    "UPDATE invitations SET status = 'ACCEPTED', accepted_by = :user_id, accepted_at = now()"
    " WHERE id = :id"
)


class InvitationConflict(Exception):  # noqa: N818 - reads as a domain condition, not an error type
    """Issuing was refused (duplicate pending invitation, or the email already has an account)."""


@dataclass(frozen=True)
class InvitationIssuer:
    """Proof that the caller may issue platform invitations. Build only from trusted code."""

    user_id: UUID | None

    @classmethod
    def bootstrap(cls) -> "InvitationIssuer":
        """The first-Super-Admin command: run by an operator with server access, no user yet."""
        return cls(user_id=None)


@dataclass(frozen=True)
class CreatedInvitation:
    invitation_id: UUID
    email: str
    token: str  # shown once to whoever issued it; only its hash is stored
    expires_at: datetime


@dataclass(frozen=True)
class InvitationPreview:
    email: str
    scope: str
    expires_at: datetime
    account_exists: bool = False


def normalize_email(email: str) -> str:
    cleaned = email.strip().lower()
    if not _EMAIL.match(cleaned) or len(cleaned) > 254:
        raise ValueError("not a valid email address")
    return cleaned


def invalid_invitation() -> AppError:
    return AppError(400, "INVALID_INVITATION", "This invitation link is invalid or has expired")


def create_platform_invitation(
    *, issuer: InvitationIssuer, email: str, role_code: str, ttl_hours: int | None = None
) -> CreatedInvitation:
    """Issue a single-use invitation for a platform account holding `role_code`."""
    settings = get_settings()
    normalized = normalize_email(email)
    invitation_id = uuid.uuid4()
    token = derive_token(invitation_id, 1, invitation_key())
    expires_at = datetime.now(UTC) + timedelta(hours=ttl_hours or settings.invitation_ttl_hours)
    try:
        with platform_session() as session:
            role = session.execute(_PLATFORM_ROLE, {"code": role_code}).first()
            if role is None:
                raise LookupError(f"no platform role with code {role_code!r}")
            if session.execute(_EMAIL_TAKEN, {"email": normalized}).first() is not None:
                raise InvitationConflict("an account with this email already exists")
            session.execute(
                _INSERT_INVITATION,
                {
                    "id": invitation_id,
                    "email": normalized,
                    "role_id": role.id,
                    "token_hash": hash_invitation_token(token),
                    "expires_at": expires_at,
                    "invited_by": issuer.user_id,
                },
            )
            write_audit_event(
                session,
                AuditEvent(
                    action="invitation.created",
                    resource_type="invitation",
                    resource_id=invitation_id,
                    actor_user_id=issuer.user_id,
                    after_values={"scope": "platform"},
                ),
            )
    except IntegrityError as exc:
        # uq_invitations_pending: one pending invitation per target and email.
        raise InvitationConflict("a pending invitation already exists for this email") from exc
    return CreatedInvitation(
        invitation_id=invitation_id, email=normalized, token=token, expires_at=expires_at
    )


def platform_accounts_exist() -> bool:
    """Whether any (non-deleted) platform account exists. For the bootstrap command's guard."""
    with platform_session() as session:
        return session.execute(_PLATFORM_ACCOUNT_EXISTS).first() is not None


def revoke_pending_platform_invitations(*, issuer: InvitationIssuer, email: str) -> int:
    """Revoke every pending platform invitation for `email` (so a fresh one can be issued)."""
    normalized = normalize_email(email)
    with platform_session() as session:
        revoked = session.execute(
            _REVOKE_PENDING, {"email": normalized, "updated_by": issuer.user_id}
        ).all()
        for row in revoked:
            write_audit_event(
                session,
                AuditEvent(
                    action="invitation.revoked",
                    resource_type="invitation",
                    resource_id=row.id,
                    actor_user_id=issuer.user_id,
                    after_values={"scope": "platform", "reason": "reissued"},
                ),
            )
    return len(revoked)


def _find_usable(token: str) -> Row[Any]:
    """The pending, unexpired invitation behind `token` (any scope), or the uniform 400."""
    claimed = invitation_id_of(token)
    if claimed is None:
        raise invalid_invitation()
    with auth_session(AuthContext(invitation_token_hash=hash_invitation_token(token))) as session:
        row = session.execute(_LOOKUP, {"token_hash": hash_invitation_token(token)}).first()
    if (
        row is None
        or row.id != claimed  # the id inside the token must be the row's own id
        or row.status != "PENDING"
        or row.expires_at <= datetime.now(UTC)
    ):
        raise invalid_invitation()
    return row


def _account_type_for(scope: str) -> str:
    return "PLATFORM" if scope == "platform" else "TENANT"


def _existing_account_type(email: str) -> str | None:
    with auth_session(AuthContext(email=email)) as session:
        found = session.execute(_ACCOUNT_TYPE, {"email": email}).first()
    return None if found is None else str(found.account_type)


def preview_invitation(token: str) -> InvitationPreview:
    """What the accept page may show: the (locked) email, scope, expiry and which flow applies.

    `account_exists` is only ever reported to the holder of a VALID token (the secret that was
    emailed to that very address), and only when the existing account could actually accept: a
    platform email invited to a tenant scope (or the reverse) is refused like any invalid link.
    """
    row = _find_usable(token)
    existing = _existing_account_type(row.email)
    if existing is not None and existing != _account_type_for(row.scope):
        raise invalid_invitation()
    if existing is not None and row.scope == "platform":
        raise invalid_invitation()  # a platform account never gains a second platform role here
    return InvitationPreview(
        email=row.email,
        scope=row.scope,
        expires_at=row.expires_at,
        account_exists=existing is not None,
    )


def _membership_and_assignment(
    session: Any, row: Row[Any], user_id: UUID, account_type: str
) -> None:
    """The rows accepting THIS invitation entails; the database re-checks each against it."""
    if row.scope == "organization":
        session.execute(
            _INSERT_ORG_MEMBERSHIP, {"organization_id": row.organization_id, "user_id": user_id}
        )
    elif row.scope == "workspace":
        session.execute(
            _INSERT_WS_MEMBERSHIP,
            {
                "organization_id": row.organization_id,
                "workspace_id": row.workspace_id,
                "user_id": user_id,
            },
        )
    session.execute(
        _INSERT_ASSIGNMENT,
        {
            "user_id": user_id,
            "account_type": account_type,
            "role_id": row.role_id,
            "scope": row.scope,
            "organization_id": row.organization_id,
            "workspace_id": row.workspace_id,
        },
    )


def accept_invitation(
    *,
    token: str,
    full_name: str,
    password: str,
    ip: str | None,
    request_id: str | None,
) -> None:
    """Create the NEW account behind `token`: password, membership, role, and end the token."""
    name = full_name.strip()
    # Policy first and independent of the token: a weak password gets the same 422 either way.
    problems = password_violations(password, full_name=name)
    if problems:
        raise AppError(422, "WEAK_PASSWORD", "Password does not meet the password policy", problems)
    row = _find_usable(token)
    problems = password_violations(password, email=row.email, full_name=name)
    if problems:
        raise AppError(422, "WEAK_PASSWORD", "Password does not meet the password policy", problems)

    account_type = _account_type_for(row.scope)
    password_hash = hash_password(password)  # slow on purpose; kept outside the transaction
    user_id = uuid.uuid4()
    accepted = False
    try:
        with auth_session(
            AuthContext(
                email=row.email,
                user_id=user_id,
                invitation_id=row.id,
                invitation_token_hash=hash_invitation_token(token),
            )
        ) as session:
            # Serialize concurrent accepts of one token: the loser finds nothing pending.
            if session.execute(_LOCK, {"id": row.id}).first() is not None and (
                session.execute(_ACCOUNT_EXISTS, {"email": row.email}).first() is None
            ):
                session.execute(
                    _INSERT_USER,
                    {
                        "id": user_id,
                        "email": row.email,
                        "full_name": name,
                        "account_type": account_type,
                    },
                )
                session.execute(
                    _INSERT_CREDENTIALS, {"user_id": user_id, "password_hash": password_hash}
                )
                _membership_and_assignment(session, row, user_id, account_type)
                session.execute(_MARK_ACCEPTED, {"user_id": user_id, "id": row.id})
                _audit_accepted(session, row, user_id, ip, request_id, method="new_account")
                accepted = True
    except IntegrityError as exc:  # lost a race on the unique email: indistinguishable from "used"
        raise invalid_invitation() from exc
    if not accepted:
        raise invalid_invitation()

    # Successor transfer: if an organization invitation was accepted, deprovision any prior admins
    if row.scope == "organization" and row.organization_id is not None:
        from app.platform_admin.organizations import deprovision_previous_org_admins

        with platform_session() as plat_session:
            deprovision_previous_org_admins(
                plat_session,
                row.organization_id,
                except_user_id=user_id,
                actor_user_id=user_id,
                reason="successor_transfer_on_acceptance",
                request_id=request_id,
                ip=ip,
            )


def accept_existing_invitation(
    *, token: str, user_id: UUID, ip: str | None, request_id: str | None
) -> None:
    """An existing, signed-in TENANT account joins the organization/workspace behind `token`.

    No password is handled and no second account is created. The invitation's email must be the
    signed-in account's own email, the account must be an active tenant account, and it must not
    already belong to the target (the database refuses a duplicate membership; the answer is the
    same uniform 400, so membership state is not revealed).
    """
    row = _find_usable(token)
    if row.scope == "platform":
        raise invalid_invitation()
    accepted = False
    try:
        with auth_session(
            AuthContext(
                email=row.email,
                user_id=user_id,
                invitation_id=row.id,
                invitation_token_hash=hash_invitation_token(token),
            )
        ) as session:
            if (
                session.execute(_LOCK, {"id": row.id}).first() is not None
                and session.execute(_USER_MATCHES, {"id": user_id, "email": row.email}).first()
                is not None
            ):
                _membership_and_assignment(session, row, user_id, "TENANT")
                session.execute(_MARK_ACCEPTED, {"user_id": user_id, "id": row.id})
                _audit_accepted(session, row, user_id, ip, request_id, method="existing_account")
                accepted = True
    except IntegrityError as exc:  # already a member, or already holds the role
        raise invalid_invitation() from exc
    if not accepted:
        raise invalid_invitation()

    # Successor transfer: if an organization invitation was accepted, deprovision any prior admins
    if row.scope == "organization" and row.organization_id is not None:
        from app.platform_admin.organizations import deprovision_previous_org_admins

        with platform_session() as plat_session:
            deprovision_previous_org_admins(
                plat_session,
                row.organization_id,
                except_user_id=user_id,
                actor_user_id=user_id,
                reason="successor_transfer_on_acceptance",
                request_id=request_id,
                ip=ip,
            )


def _audit_accepted(
    session: Any,
    row: Row[Any],
    user_id: UUID,
    ip: str | None,
    request_id: str | None,
    *,
    method: str,
) -> None:
    write_audit_event(
        session,
        AuditEvent(
            action="invitation.accepted",
            resource_type="invitation",
            resource_id=row.id,
            actor_user_id=user_id,
            request_id=request_id,
            ip_address=ip,
            after_values={"scope": row.scope, "method": method},
        ),
    )


# Kept for the callers and tests written against the platform-only slice.
accept_platform_invitation = accept_invitation

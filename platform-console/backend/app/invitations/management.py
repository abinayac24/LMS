"""Invitation management on an already-open, correctly scoped database session.

These functions never choose a session or decide who the caller is. The caller opens the session
that matches the surface and has already authorized the caller:
- a workspace admin: `access.session()` (row-level security limits every statement to that
  workspace's invitations, and the app role may only touch scope='workspace' rows there);
- a Super Admin: a platform session (all scopes, metadata only).

The invitation token is never returned by anything here and never stored: it is derived from the
invitation id and version when the email job runs (ADR-0026). `token_hash` is write-only for these
roles (column privileges), which is why a renewal computes the next token itself.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, Integer, Text, Uuid, column, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql import table

from app.audit.writer import AuditEvent, write_audit_event
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.pagination import PageParams, SortSpec
from app.invitations.tokens import derive_token, hash_invitation_token, invitation_key

SORTABLE_COLUMNS = ("created_at", "expires_at", "email", "status")
STATUS_FILTERS = ("PENDING", "ACCEPTED", "REVOKED")

_invitations = table(
    "invitations",
    column("id", Uuid),
    column("scope", Text),
    column("organization_id", Uuid),
    column("workspace_id", Uuid),
    column("email", Text),
    column("role_id", Uuid),
    column("status", Text),
    column("expires_at", DateTime(timezone=True)),
    column("last_sent_at", DateTime(timezone=True)),
    column("resend_count", Integer),
    column("created_at", DateTime(timezone=True)),
    column("token_version", Integer),
    column("invited_by", Uuid),
)
_LISTED = (
    _invitations.c.id,
    _invitations.c.scope,
    _invitations.c.organization_id,
    _invitations.c.workspace_id,
    _invitations.c.email,
    _invitations.c.role_id,
    _invitations.c.status,
    _invitations.c.expires_at,
    _invitations.c.last_sent_at,
    _invitations.c.resend_count,
    _invitations.c.created_at,
)

_INSERT = text(
    "INSERT INTO invitations (id, scope, organization_id, workspace_id, email, role_id,"
    " token_hash, expires_at, invited_by, last_sent_at)"
    " VALUES (:id, :scope, :organization_id, :workspace_id, :email, :role_id, :token_hash,"
    " :expires_at, :invited_by, now())"
)
_LOCK_PENDING = text(
    "SELECT id, scope, organization_id, workspace_id, token_version FROM invitations"
    " WHERE id = :id AND status = 'PENDING' FOR UPDATE"
)
_STATUS_OF = text("SELECT status FROM invitations WHERE id = :id")
_RENEW = text(
    "UPDATE invitations SET token_hash = :token_hash, token_version = :version,"
    " expires_at = :expires_at, last_sent_at = now(), resend_count = resend_count + 1,"
    " updated_by = :updated_by WHERE id = :id AND status = 'PENDING'"
)
_REVOKE = text(
    "UPDATE invitations SET status = 'REVOKED', revoked_at = now(), updated_by = :updated_by"
    " WHERE id = :id AND status = 'PENDING' RETURNING scope, organization_id, workspace_id"
)


@dataclass(frozen=True)
class Target:
    """Where an invitation points. The database re-checks every id (scope matrix, keys)."""

    scope: str
    organization_id: UUID | None = None
    workspace_id: UUID | None = None


@dataclass(frozen=True)
class Delivery:
    """What the email job needs, identifiers only."""

    invitation_id: UUID
    token_version: int
    scope: str
    organization_id: UUID | None
    workspace_id: UUID | None
    expires_at: datetime


def _constraint(exc: IntegrityError) -> str:
    diag = getattr(exc.orig, "diag", None)
    return str(getattr(diag, "constraint_name", "") or "")


def _map_integrity_error(exc: IntegrityError) -> AppError:
    name = _constraint(exc)
    if name == "uq_invitations_pending":
        return AppError(
            409,
            "INVITATION_ALREADY_PENDING",
            "A pending invitation already exists for this email",
        )
    if name.startswith("fk_invitations_role"):
        return AppError(422, "INVALID_ROLE", "That role cannot be used for this invitation")
    # An unknown organization/workspace, a mismatched pair, a broken scope matrix.
    return AppError(422, "INVALID_INVITATION_TARGET", "That invitation target is not valid")


def _audit(
    session: Session,
    *,
    action: str,
    invitation_id: UUID,
    scope: str,
    organization_id: UUID | None,
    workspace_id: UUID | None,
    actor: UUID | None,
    request_id: str | None,
    ip: str | None,
    extra: dict[str, object] | None = None,
) -> None:
    write_audit_event(
        session,
        AuditEvent(
            action=action,
            resource_type="invitation",
            resource_id=invitation_id,
            actor_user_id=actor,
            organization_id=organization_id,
            workspace_id=workspace_id,
            request_id=request_id,
            ip_address=ip,
            after_values={"scope": scope, **(extra or {})},
        ),
    )


def create_invitation(
    session: Session,
    *,
    target: Target,
    email: str,
    role_id: UUID,
    invited_by: UUID,
    request_id: str | None,
    ip: str | None,
) -> Delivery:
    settings = get_settings()
    invitation_id = uuid.uuid4()
    token = derive_token(invitation_id, 1, invitation_key())
    expires_at = datetime.now(UTC) + timedelta(hours=settings.invitation_ttl_hours)
    try:
        session.execute(
            _INSERT,
            {
                "id": invitation_id,
                "scope": target.scope,
                "organization_id": target.organization_id,
                "workspace_id": target.workspace_id,
                "email": email,
                "role_id": role_id,
                "token_hash": hash_invitation_token(token),
                "expires_at": expires_at,
                "invited_by": invited_by,
            },
        )
    except IntegrityError as exc:
        raise _map_integrity_error(exc) from exc
    _audit(
        session,
        action="invitation.created",
        invitation_id=invitation_id,
        scope=target.scope,
        organization_id=target.organization_id,
        workspace_id=target.workspace_id,
        actor=invited_by,
        request_id=request_id,
        ip=ip,
    )
    return Delivery(
        invitation_id,
        1,
        target.scope,
        target.organization_id,
        target.workspace_id,
        expires_at,
    )


def _not_found_or_final(session: Session, invitation_id: UUID) -> AppError:
    row = session.execute(_STATUS_OF, {"id": invitation_id}).first()
    if row is None:  # missing, or another tenant's (row-level security hides it): same answer
        return AppError(404, "INVITATION_NOT_FOUND", "Invitation not found")
    return AppError(409, "INVITATION_NOT_PENDING", "Only a pending invitation can be changed")


def renew_invitation(
    session: Session,
    *,
    invitation_id: UUID,
    actor: UUID,
    request_id: str | None,
    ip: str | None,
) -> Delivery:
    """Resend: a NEW token (the old link stops working) and a fresh expiry."""
    current = session.execute(_LOCK_PENDING, {"id": invitation_id}).first()
    if current is None:
        raise _not_found_or_final(session, invitation_id)
    version = int(current.token_version) + 1
    token = derive_token(invitation_id, version, invitation_key())
    expires_at = datetime.now(UTC) + timedelta(hours=get_settings().invitation_ttl_hours)
    session.execute(
        _RENEW,
        {
            "id": invitation_id,
            "token_hash": hash_invitation_token(token),
            "version": version,
            "expires_at": expires_at,
            "updated_by": actor,
        },
    )
    _audit(
        session,
        action="invitation.resent",
        invitation_id=invitation_id,
        scope=current.scope,
        organization_id=current.organization_id,
        workspace_id=current.workspace_id,
        actor=actor,
        request_id=request_id,
        ip=ip,
        extra={"count": version - 1},
    )
    return Delivery(
        invitation_id,
        version,
        current.scope,
        current.organization_id,
        current.workspace_id,
        expires_at,
    )


def revoke_invitation(
    session: Session,
    *,
    invitation_id: UUID,
    actor: UUID,
    request_id: str | None,
    ip: str | None,
) -> None:
    row = session.execute(_REVOKE, {"id": invitation_id, "updated_by": actor}).first()
    if row is None:
        raise _not_found_or_final(session, invitation_id)
    _audit(
        session,
        action="invitation.revoked",
        invitation_id=invitation_id,
        scope=row.scope,
        organization_id=row.organization_id,
        workspace_id=row.workspace_id,
        actor=actor,
        request_id=request_id,
        ip=ip,
        extra={"reason": "revoked"},
    )


def get_invitation(
    session: Session, invitation_id: UUID, *, workspace_id: UUID | None = None
) -> Any:
    query = select(*_LISTED).where(_invitations.c.id == invitation_id)
    if workspace_id is not None:
        query = query.where(_invitations.c.workspace_id == workspace_id)
    row = session.execute(query).first()
    if row is None:
        raise AppError(404, "INVITATION_NOT_FOUND", "Invitation not found")
    return row


def list_invitations(
    session: Session,
    page: PageParams,
    sort: SortSpec,
    *,
    status: str | None = None,
    email: str | None = None,
    scope: str | None = None,
    workspace_id: UUID | None = None,
) -> tuple[list[Any], int]:
    conditions: list[Any] = []
    if workspace_id is not None:
        conditions.append(_invitations.c.workspace_id == workspace_id)
    if status is not None:
        conditions.append(_invitations.c.status == status)
    if email is not None:
        conditions.append(_invitations.c.email == email)
    if scope is not None:
        conditions.append(_invitations.c.scope == scope)
    sort_column = getattr(_invitations.c, sort.field)  # validated against SORTABLE_COLUMNS
    ordering = sort_column.asc() if sort.order == "asc" else sort_column.desc()
    rows = session.execute(
        select(*_LISTED)
        .where(*conditions)
        .order_by(ordering, _invitations.c.id)
        .limit(page.page_size)
        .offset(page.offset)
    ).all()
    total = session.execute(
        select(func.count()).select_from(_invitations).where(*conditions)
    ).scalar_one()
    return list(rows), int(total)

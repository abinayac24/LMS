"""Invitation management for Super Admins: all scopes, on the platform database role.

The platform role cannot tell who is calling (ADR-0018), so EVERY function here takes the
`PlatformActor` that `require_platform_permission` produced: no actor, no platform session. The
route layer checks the specific permission (create / view / update / delete); this module opens the
session, applies the account-type rule, and delegates to `management.py` for the work.

Account-type rule (ADR-0024): a PLATFORM account and a TENANT account never share an email. So a
platform invitation needs an email with no account at all, and an organization/workspace
invitation is refused for an email that already belongs to a platform account. The refusal is one
generic 409, and it does not say which of the two cases applied.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.authorization.escalation import require_holds, role_permission_codes
from app.core.exceptions import AppError
from app.core.pagination import PageParams, SortSpec
from app.database.platform import platform_session
from app.invitations import management
from app.invitations.management import Delivery, Target
from app.platform_admin.actor import PlatformActor

_ACCOUNT_TYPE = text("SELECT account_type FROM users WHERE email = :email AND deleted_at IS NULL")


def _not_possible() -> AppError:
    return AppError(
        409,
        "INVITATION_NOT_POSSIBLE",
        "An invitation cannot be created for this email address",
    )


def create(
    actor: PlatformActor,
    *,
    target: Target,
    email: str,
    role_id: UUID,
    request_id: str | None,
    ip: str | None,
) -> Delivery:
    with platform_session() as session:
        if target.scope == "platform":
            # Inviting someone INTO a platform role hands them its permissions on acceptance, so
            # the inviter must already hold all of them (ADR-0039). Checked before anything that
            # depends on the email, so the refusal says nothing about the address.
            require_holds(actor.user_id, role_permission_codes(session, role_id))
        existing = session.execute(_ACCOUNT_TYPE, {"email": email}).first()
        if existing is not None and (
            target.scope == "platform" or existing.account_type != "TENANT"
        ):
            raise _not_possible()
        return management.create_invitation(
            session,
            target=target,
            email=email,
            role_id=role_id,
            invited_by=actor.user_id,
            request_id=request_id,
            ip=ip,
        )


def resend(
    actor: PlatformActor, invitation_id: UUID, *, request_id: str | None, ip: str | None
) -> Delivery:
    with platform_session() as session:
        return management.renew_invitation(
            session,
            invitation_id=invitation_id,
            actor=actor.user_id,
            request_id=request_id,
            ip=ip,
        )


def revoke(
    actor: PlatformActor, invitation_id: UUID, *, request_id: str | None, ip: str | None
) -> None:
    with platform_session() as session:
        management.revoke_invitation(
            session,
            invitation_id=invitation_id,
            actor=actor.user_id,
            request_id=request_id,
            ip=ip,
        )


def get(actor: PlatformActor, invitation_id: UUID) -> Any:
    with platform_session() as session:
        return management.get_invitation(session, invitation_id)


def listing(
    actor: PlatformActor,
    page: PageParams,
    sort: SortSpec,
    *,
    status: str | None,
    email: str | None,
    scope: str | None,
) -> tuple[list[Any], int]:
    with platform_session() as session:
        return management.list_invitations(
            session, page, sort, status=status, email=email, scope=scope
        )

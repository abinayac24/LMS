"""Identity queries. All run on a tenant-bound session, so RLS scopes every row."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import func

from app.authz.types import Grant
from app.modules.identity.models import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    User,
    UserCredential,
    UserRole,
    UserSession,
)


@dataclass(frozen=True)
class MemberLogin:
    user: User
    credential: UserCredential
    membership: TenantMembership


@dataclass(frozen=True)
class RoleAssignmentView:
    role_key: str
    role_name: str
    scope_type: str
    scope_id: uuid.UUID | None


def _active_assignment_clause() -> ColumnElement[bool]:
    return and_(
        UserRole.valid_from <= func.now(),
        or_(UserRole.valid_to.is_(None), UserRole.valid_to > func.now()),
    )


async def find_member_for_login(session: AsyncSession, email: str) -> MemberLogin | None:
    """User + credentials + membership of the *current tenant* (RLS hides everyone else)."""
    row = (
        await session.execute(
            select(User, UserCredential, TenantMembership)
            .join(UserCredential, UserCredential.user_id == User.id)
            .join(TenantMembership, TenantMembership.user_id == User.id)
            .where(User.email == email)
        )
    ).first()
    return MemberLogin(*row) if row else None


@dataclass(frozen=True)
class ActiveMember:
    membership_id: uuid.UUID
    user_type: str
    membership_status: str
    user_status: str
    email: str
    full_name: str
    session_revoked: bool
    session_expired: bool
    must_change_password: bool = False


async def load_active_member(
    session: AsyncSession, user_id: uuid.UUID, session_id: uuid.UUID
) -> ActiveMember | None:
    row = (
        await session.execute(
            select(
                TenantMembership.id,
                TenantMembership.user_type,
                TenantMembership.status,
                User.status,
                User.email,
                User.full_name,
                UserSession.revoked_at,
                UserSession.revoked_reason,
                UserSession.expires_at,
                UserCredential.must_change_password,
            )
            .select_from(TenantMembership)
            .join(User, User.id == TenantMembership.user_id)
            .outerjoin(UserCredential, UserCredential.user_id == TenantMembership.user_id)
            .outerjoin(
                UserSession,
                and_(UserSession.id == session_id, UserSession.user_id == TenantMembership.user_id),
            )
            .where(TenantMembership.user_id == user_id)
        )
    ).first()
    if row is None:
        return None
    (
        m_id,
        user_type,
        m_status,
        u_status,
        email,
        full_name,
        revoked_at,
        revoked_reason,
        expires_at,
        must_change,
    ) = row
    return ActiveMember(
        membership_id=m_id,
        user_type=user_type,
        membership_status=m_status,
        user_status=u_status,
        email=str(email),
        full_name=full_name,
        # "rotated" rows stay usable until the access token expires (in-flight requests);
        # logout, reuse detection and admin revocation overwrite the reason on the whole family.
        session_revoked=expires_at is None
        or (revoked_at is not None and revoked_reason != "rotated"),
        session_expired=expires_at is not None and expires_at <= datetime.now(expires_at.tzinfo),
        must_change_password=bool(must_change),
    )


async def load_grants(
    session: AsyncSession, user_id: uuid.UUID
) -> tuple[list[Grant], datetime | None]:
    """Effective grants for the user plus the earliest upcoming ``valid_to`` (cache TTL cap)."""
    rows = (
        await session.execute(
            select(Permission.key, UserRole.scope_type, UserRole.scope_id, UserRole.valid_to)
            .select_from(UserRole)
            .join(
                RolePermission,
                and_(
                    RolePermission.tenant_id == UserRole.tenant_id,
                    RolePermission.role_id == UserRole.role_id,
                ),
            )
            .join(Permission, Permission.id == RolePermission.permission_id)
            .join(Role, and_(Role.tenant_id == UserRole.tenant_id, Role.id == UserRole.role_id))
            .where(
                UserRole.user_id == user_id,
                _active_assignment_clause(),
                Role.status == "active",  # an inactive role grants nothing (assignments are kept)
            )
        )
    ).all()
    grants = sorted(
        {Grant(key, scope_type, scope_id) for key, scope_type, scope_id, _ in rows},
        key=lambda g: (g.permission, g.scope_type, str(g.scope_id)),
    )
    expiries = [valid_to for *_, valid_to in rows if valid_to is not None]
    return grants, (min(expiries) if expiries else None)


async def load_role_assignments(
    session: AsyncSession, user_id: uuid.UUID
) -> list[RoleAssignmentView]:
    rows = (
        await session.execute(
            select(Role.key, Role.name, UserRole.scope_type, UserRole.scope_id)
            .select_from(UserRole)
            .join(Role, and_(Role.tenant_id == UserRole.tenant_id, Role.id == UserRole.role_id))
            .where(
                UserRole.user_id == user_id, _active_assignment_clause(), Role.status == "active"
            )
            .order_by(Role.key, UserRole.scope_type)
        )
    ).all()
    return [RoleAssignmentView(*row) for row in rows]

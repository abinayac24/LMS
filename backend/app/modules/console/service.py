"""Use-cases behind the console link. Every tenant-owned row is touched with an explicit
``switch_tenant`` (RLS limits the query to that one tenant) and the context is cleared afterwards."""

import hashlib
import json
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    ValidationFailedError,
)
from app.db.tenant_context import clear_tenant, switch_tenant
from app.modules.auth.passwords import hash_password
from app.modules.console import schemas as s
from app.modules.console.models import UserInvitation
from app.modules.identity.models import (
    Role,
    TenantMembership,
    User,
    UserCredential,
    UserRole,
    UserSession,
)
from app.modules.institution.models import Campus, Institution
from app.modules.tenants.models import Tenant
from app.modules.tenants.provisioning import create_member, provision_system_roles

_SLUG = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
_PROFILE_FIELDS = tuple(s.ProfileFields.model_fields)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def slug_for(code: str) -> str:
    slug = code.lower().replace("_", "-")
    if not _SLUG.fullmatch(slug):
        raise ValidationFailedError(
            "The code cannot be used as a web address",
            details=[
                {"field": "code", "message": "Use letters and digits, with '-' or '_' inside"}
            ],
        )
    return slug


# ----------------------------------------------------------------------------- reading
async def _admins(db: AsyncSession) -> list[s.AdminOut]:
    """Institution administrators of the CURRENT tenant (tenant context must be switched)."""
    rows = (
        await db.execute(
            select(
                User.id,
                User.full_name,
                User.email,
                TenantMembership.status,
                UserCredential.must_change_password,
            )
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .join(TenantMembership, TenantMembership.user_id == User.id)
            .outerjoin(UserCredential, UserCredential.user_id == User.id)
            .where(Role.key == "institution_admin", UserRole.scope_type == "tenant")
            .order_by(User.full_name)
        )
    ).all()
    pending: dict[uuid.UUID, datetime] = {}
    if rows:
        for user_id, expires_at in (
            await db.execute(
                select(UserInvitation.user_id, func.max(UserInvitation.expires_at))
                .where(UserInvitation.accepted_at.is_(None))
                .group_by(UserInvitation.user_id)
            )
        ).all():
            pending[user_id] = expires_at
    now = datetime.now(UTC)
    out: list[s.AdminOut] = []
    for user_id, name, email, membership_status, must_change in rows:
        if membership_status != "active":
            state = "suspended"
        elif not must_change:
            state = "active"
        elif pending.get(user_id) is not None and pending[user_id] > now:
            state = "invited"
        else:
            state = "invitation_expired"
        out.append(
            s.AdminOut(
                user_id=user_id,
                full_name=name,
                email=email,
                state=state,  # type: ignore[arg-type]
                invitation_expires_at=pending.get(user_id) if state == "invited" else None,
            )
        )
    return out


async def _campus_count(db: AsyncSession) -> int:
    return int(await db.scalar(select(func.count(Campus.id)).where(Campus.status == "active")) or 0)


async def _limit(db: AsyncSession, tenant_id: uuid.UUID) -> int | None:
    value = await db.scalar(
        text("SELECT max_campuses FROM tenant_limits WHERE tenant_id = :t"), {"t": tenant_id}
    )
    return int(value) if value is not None else None


async def _summary(db: AsyncSession, tenant: Tenant) -> s.OrganizationSummary:
    await switch_tenant(db, tenant.id)
    try:
        institution = await db.scalar(select(Institution).where(Institution.tenant_id == tenant.id))
        members = int(
            await db.scalar(
                select(func.count(TenantMembership.id)).where(TenantMembership.status == "active")
            )
            or 0
        )
        admins = await _admins(db)
        campuses = await _campus_count(db)
        limit = await _limit(db, tenant.id)
    finally:
        await clear_tenant(db)
    first = admins[0] if admins else None
    return s.OrganizationSummary(
        id=tenant.id,
        name=tenant.name,
        code=institution.institution_code if institution else None,
        slug=tenant.slug,
        type=tenant.type,
        status=tenant.status,
        created_at=tenant.created_at,
        max_campuses=limit,
        campus_count=campuses,
        member_count=members,
        admin_email=first.email if first else None,
        admin_state=first.state if first else None,
    )


async def organization_detail(db: AsyncSession, tenant_id: uuid.UUID) -> s.OrganizationDetail:
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Organization not found")
    summary = await _summary(db, tenant)
    await switch_tenant(db, tenant_id)
    try:
        institution = await db.scalar(select(Institution).where(Institution.tenant_id == tenant_id))
        admins = await _admins(db)
    finally:
        await clear_tenant(db)
    profile = s.ProfileFields(
        **({f: getattr(institution, f) for f in _PROFILE_FIELDS} if institution else {})
    )
    return s.OrganizationDetail(
        **summary.model_dump(),
        timezone=tenant.timezone,
        institution_version=institution.version if institution else None,
        profile=profile,
        display_name=institution.display_name if institution else None,
        admins=admins,
    )


_SORTABLE = {"created_at": Tenant.created_at, "name": Tenant.name, "status": Tenant.status}


async def list_organizations(
    db: AsyncSession,
    *,
    q: str | None,
    status: str | None,
    page: int,
    page_size: int,
    sort: str = "created_at",
    descending: bool = True,
    ids: list[uuid.UUID] | None = None,
) -> s.OrganizationPage:
    stmt = select(Tenant)
    if ids is not None:
        stmt = stmt.where(Tenant.id.in_(ids))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(Tenant.name.ilike(like) | Tenant.slug.ilike(like))
    if status:
        stmt = stmt.where(Tenant.status == status)
    total = int(await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    column = _SORTABLE.get(sort, Tenant.created_at)
    tenants = list(
        (
            await db.execute(
                stmt.order_by(column.desc() if descending else column.asc(), Tenant.id)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).scalars()
    )
    return s.OrganizationPage(items=[await _summary(db, t) for t in tenants], total=total)


async def stats(db: AsyncSession) -> s.Stats:
    tenants = list((await db.execute(select(Tenant).order_by(Tenant.created_at.desc()))).scalars())
    campuses = members = campuses_total = pending = 0
    for t in tenants:
        await switch_tenant(db, t.id)
        campuses += await _campus_count(db)
        campuses_total += int(await db.scalar(select(func.count(Campus.id))) or 0)
        pending += sum(1 for a in await _admins(db) if a.state == "invited")
        members += int(
            await db.scalar(
                select(func.count(TenantMembership.id)).where(TenantMembership.status == "active")
            )
            or 0
        )
    await clear_tenant(db)
    active = sum(1 for t in tenants if t.status == "active")
    suspended = sum(1 for t in tenants if t.status == "suspended")
    return s.Stats(
        organizations_total=len(tenants),
        organizations_active=active,
        organizations_suspended=suspended,
        campuses_total=campuses_total,
        campuses_active=campuses,
        members_active=members,
        admin_invitations_pending=pending,
        recent=[await _summary(db, t) for t in tenants[:5]],
    )


# --------------------------------------------------------------------------- invitations
async def _issue_invitation(
    db: AsyncSession, settings: Settings, tenant_id: uuid.UUID, user_id: uuid.UUID
) -> tuple[str, datetime]:
    """Expire any open invitation of the person and issue a new single-use token."""
    now = datetime.now(UTC)
    await db.execute(
        update(UserInvitation)
        .where(UserInvitation.user_id == user_id, UserInvitation.accepted_at.is_(None))
        .values(expires_at=now)
    )
    token = secrets.token_urlsafe(32)
    expires = now + timedelta(hours=settings.invitation_ttl_hours)
    await db.execute(
        insert(UserInvitation).values(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            token_hash=_hash(token),
            expires_at=expires,
        )
    )
    return token, expires


async def _new_admin(
    db: AsyncSession, settings: Settings, tenant_id: uuid.UUID, email: str, full_name: str
) -> tuple[uuid.UUID, str, datetime]:
    # A random, never-disclosed password: nobody signs in until the invitation is accepted.
    member = await create_member(
        db,
        tenant_id,
        email=email,
        full_name=full_name,
        password=secrets.token_urlsafe(48),
        role_key="institution_admin",
    )
    await db.execute(
        update(UserCredential)
        .where(UserCredential.user_id == member.user_id)
        .values(must_change_password=True)
    )
    token, expires = await _issue_invitation(db, settings, tenant_id, member.user_id)
    return member.user_id, token, expires


def _email_in_use(exc: IntegrityError) -> ConflictError | None:
    if "uq_users_email" in str(exc.orig):
        return ConflictError(
            "This administrator email address is already registered on the platform",
            code="ADMIN_EMAIL_IN_USE",
        )
    return None


# ------------------------------------------------------------------------- provisioning
def _apply_profile(institution: Institution, fields: dict[str, Any]) -> None:
    for name, value in fields.items():
        if name in _PROFILE_FIELDS and value is not None:
            setattr(institution, name, value)


async def create_organization(
    db: AsyncSession, settings: Settings, body: s.OrganizationCreate
) -> s.CreatedOrganization:
    """Tenant + system roles + institution record + limit + first administrator + invitation in ONE
    transaction: any failure rolls everything back (no half-created organization)."""
    slug = slug_for(body.code)
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext('platform:provision:' || :s))"), {"s": slug}
    )
    if await db.scalar(select(Tenant.id).where(Tenant.slug == slug)) is not None:
        raise ConflictError("An organization with this code already exists", code="DUPLICATE")
    try:
        tenant_id = (
            await db.execute(
                text("SELECT platform_create_tenant(:n, :s, :t, :tz)"),
                {"n": body.name, "s": slug, "t": body.type, "tz": body.timezone},
            )
        ).scalar_one()
        await switch_tenant(db, tenant_id)  # every tenant-owned row below uses this tenant
        await provision_system_roles(db, tenant_id)
        institution = await db.scalar(select(Institution).where(Institution.tenant_id == tenant_id))
        assert institution is not None
        institution.institution_code = body.code.upper()
        _apply_profile(institution, body.model_dump(include=set(_PROFILE_FIELDS)))
        await db.flush()
        await db.execute(
            text("INSERT INTO tenant_limits (tenant_id, max_campuses) VALUES (:t, :m)"),
            {"t": tenant_id, "m": body.max_campuses},
        )
        user_id, token, expires = await _new_admin(
            db, settings, tenant_id, body.admin_email, body.admin_full_name
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()  # nothing of the organization survives
        if (conflict := _email_in_use(exc)) is not None:
            raise conflict from exc
        if "uq_tenants_slug" in str(exc.orig):
            raise ConflictError(
                "An organization with this code already exists", code="DUPLICATE"
            ) from exc
        raise
    db.expire_all()
    return s.CreatedOrganization(
        organization=await organization_detail(db, tenant_id),
        invitation=s.InvitationIssued(
            user_id=user_id,
            email=body.admin_email.lower(),
            full_name=body.admin_full_name,
            slug=slug,
            token=token,
            expires_at=expires,
        ),
    )


# ------------------------------------------------------------------------------ changes
async def update_organization(
    db: AsyncSession, tenant_id: uuid.UUID, body: s.OrganizationUpdate
) -> s.OrganizationDetail:
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Organization not found")
    changes = body.model_dump(exclude_unset=True)
    await switch_tenant(db, tenant_id)
    try:
        institution = await db.scalar(select(Institution).where(Institution.tenant_id == tenant_id))
        if changes.get("name"):
            tenant.name = changes["name"]
            if institution:
                institution.display_name = changes["name"]
        if changes.get("type"):
            tenant.type = changes["type"]
            if institution:
                institution.institution_type = changes["type"]
        if changes.get("timezone"):
            tenant.timezone = changes["timezone"]
            if institution:
                institution.timezone = changes["timezone"]
        if institution:
            # Only fields the console actually sent: a value the institution admin changed on 5173
            # is never overwritten by an unrelated edit. An explicit null clears the field.
            for name in _PROFILE_FIELDS:
                if name in changes:
                    setattr(institution, name, changes[name])
        await db.flush()
    finally:
        await clear_tenant(db)
    await db.commit()
    db.expire_all()
    return await organization_detail(db, tenant_id)


async def set_status(
    db: AsyncSession, tenant_id: uuid.UUID, *, active: bool
) -> s.OrganizationDetail:
    """Suspend or reactivate. Data is untouched; the tenant resolver refuses inactive tenants on
    every request, so sign-in and existing sessions stop immediately."""
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Organization not found")
    target = "active" if active else "suspended"
    if tenant.status != target:
        if active and tenant.status not in ("suspended", "pending"):
            raise BusinessRuleError(
                f"A {tenant.status} organization cannot be activated", code="INVALID_TRANSITION"
            )
        if not active and tenant.status != "active":
            raise BusinessRuleError(
                f"A {tenant.status} organization cannot be suspended", code="INVALID_TRANSITION"
            )
        await db.execute(
            text("SELECT platform_set_tenant_status(:i, :s)"), {"i": tenant_id, "s": target}
        )
        await db.commit()
        db.expire_all()
    return await organization_detail(db, tenant_id)


async def set_limits(
    db: AsyncSession, tenant_id: uuid.UUID, body: s.LimitsIn
) -> s.OrganizationDetail:
    if await db.get(Tenant, tenant_id) is None:
        raise NotFoundError("Organization not found")
    await switch_tenant(db, tenant_id)
    try:
        used = await _campus_count(db)
        if body.max_campuses < used:
            raise BusinessRuleError(
                f"This organization already has {used} active campuses. "
                "Deactivate some first, or choose a limit of at least that many.",
                code="LIMIT_BELOW_USAGE",
            )
        await db.execute(
            text(
                "INSERT INTO tenant_limits (tenant_id, max_campuses) VALUES (:t, :m) "
                "ON CONFLICT (tenant_id) DO UPDATE SET max_campuses = EXCLUDED.max_campuses, "
                "version = tenant_limits.version + 1, updated_at = now()"
            ),
            {"t": tenant_id, "m": body.max_campuses},
        )
    finally:
        await clear_tenant(db)
    await db.commit()
    return await organization_detail(db, tenant_id)


async def issue_admin_invitation(
    db: AsyncSession, settings: Settings, tenant_id: uuid.UUID, body: s.AdminInvitationIn
) -> s.InvitationIssued:
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Organization not found")
    slug = tenant.slug
    await switch_tenant(db, tenant_id)
    try:
        if body.admin_email is not None:
            if not body.admin_full_name:
                raise ValidationFailedError(
                    "The new administrator's name is required",
                    details=[{"field": "admin_full_name", "message": "Required"}],
                )
            current = await _admins(db)
            try:
                user_id, token, expires = await _new_admin(
                    db, settings, tenant_id, body.admin_email, body.admin_full_name
                )
            except IntegrityError as exc:
                await db.rollback()
                if (conflict := _email_in_use(exc)) is not None:
                    raise conflict from exc
                raise
            if body.revoke_previous:
                # The previous administrator loses access now: membership suspended (refused on
                # every request) and every session of theirs in this institution ended.
                now = datetime.now(UTC)
                for old in current:
                    await db.execute(
                        update(TenantMembership)
                        .where(TenantMembership.user_id == old.user_id)
                        .values(status="suspended")
                    )
                    await db.execute(
                        update(UserSession)
                        .where(
                            UserSession.tenant_id == tenant_id,
                            UserSession.user_id == old.user_id,
                            UserSession.revoked_at.is_(None),
                        )
                        .values(revoked_at=now, revoked_reason="admin")
                    )
            email, full_name = body.admin_email.lower(), body.admin_full_name
        else:
            admins = [a for a in await _admins(db) if a.state != "suspended"]
            target = next((a for a in admins if a.state in ("invited", "invitation_expired")), None)
            if target is None:
                if admins:
                    raise BusinessRuleError(
                        "This administrator has already activated the account",
                        code="ALREADY_ACTIVATED",
                    )
                raise NotFoundError("No administrator to invite")
            user_id = target.user_id
            token, expires = await _issue_invitation(db, settings, tenant_id, user_id)
            email, full_name = target.email, target.full_name
    finally:
        await clear_tenant(db)
    await db.commit()
    return s.InvitationIssued(
        user_id=user_id,
        email=email,
        full_name=full_name,
        slug=slug,
        token=token,
        expires_at=expires,
    )


async def _suspend_admins(db: AsyncSession, tenant_id: uuid.UUID, admins: list[s.AdminOut]) -> int:
    """Suspend the memberships (refused on every request), end every session and cancel any open
    invitation of the given administrators. Returns how many were newly suspended."""
    now = datetime.now(UTC)
    count = 0
    for admin in admins:
        if admin.state != "suspended":
            count += 1
        await db.execute(
            update(TenantMembership)
            .where(TenantMembership.user_id == admin.user_id)
            .values(status="suspended")
        )
        await db.execute(
            update(UserSession)
            .where(
                UserSession.tenant_id == tenant_id,
                UserSession.user_id == admin.user_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now, revoked_reason="admin")
        )
        await db.execute(
            update(UserInvitation)
            .where(UserInvitation.user_id == admin.user_id, UserInvitation.accepted_at.is_(None))
            .values(expires_at=now)
        )
    return count


async def change_admin(
    db: AsyncSession, settings: Settings, tenant_id: uuid.UUID, body: s.AdminChangeIn
) -> s.AdminChangeOut:
    """Record / keep the administrator, revoke the current ones and invite, in ONE transaction.

    Rules (all validated before anything is written):
    - an invitation exists only when ``send_invitation`` is set;
    - ``revoke_current`` suspends every administrator that existed before this call, with or
      without an e-mail change;
    - the same person cannot be revoked and invited at once;
    - an administrator who already activated the account cannot be invited again;
    - inviting a suspended administrator (same e-mail) restores their access.
    """
    tenant = await db.get(Tenant, tenant_id)
    if tenant is None:
        raise NotFoundError("Organization not found")
    slug = tenant.slug
    await switch_tenant(db, tenant_id)
    try:
        current = await _admins(db)
        by_email = {a.email.lower(): a for a in current}
        wanted = body.admin_email.lower() if body.admin_email else None
        target = by_email.get(wanted) if wanted else (current[0] if current else None)
        creating = wanted is not None and target is None

        if creating and not body.admin_full_name:
            raise ValidationFailedError(
                "The new administrator's name is required",
                details=[{"field": "admin_full_name", "message": "Required"}],
            )
        if target is None and not creating:
            raise NotFoundError("No administrator to change")
        if target is not None:
            if body.send_invitation and body.revoke_current:
                raise BusinessRuleError(
                    "The same administrator cannot be revoked and invited in one step",
                    code="CONFLICTING_ADMIN_ACTIONS",
                )
            if body.send_invitation and target.state == "active":
                raise BusinessRuleError(
                    "This administrator has already activated the account",
                    code="ALREADY_ACTIVATED",
                )

        token: str | None = None
        expires: datetime | None = None
        if creating:
            assert wanted is not None and body.admin_full_name is not None
            try:
                user_id, token, expires = await _new_admin(
                    db, settings, tenant_id, wanted, body.admin_full_name
                )
            except IntegrityError as exc:
                await db.rollback()
                if (conflict := _email_in_use(exc)) is not None:
                    raise conflict from exc
                raise
            email, full_name = wanted, body.admin_full_name
            if not body.send_invitation:
                token, expires = None, None  # recorded only: nothing is delivered
        else:
            assert target is not None
            user_id, email, full_name = target.user_id, target.email, target.full_name

        revoked = await _suspend_admins(db, tenant_id, current) if body.revoke_current else 0

        if body.send_invitation and not creating:
            assert target is not None
            if target.state == "suspended":  # restore access: new secret password + invitation
                await db.execute(
                    update(TenantMembership)
                    .where(TenantMembership.user_id == user_id)
                    .values(status="active")
                )
                await db.execute(
                    update(UserCredential)
                    .where(UserCredential.user_id == user_id)
                    .values(
                        password_hash=await hash_password(secrets.token_urlsafe(48)),
                        must_change_password=True,
                    )
                )
            token, expires = await _issue_invitation(db, settings, tenant_id, user_id)
    finally:
        await clear_tenant(db)
    await db.commit()
    return s.AdminChangeOut(
        user_id=user_id,
        email=email,
        full_name=full_name,
        slug=slug,
        created=creating,
        revoked=revoked,
        invited=token is not None,
        token=token,
        expires_at=expires,
    )


# ----------------------------------------------------------------------------- entitlements
_ENTITLEMENTS_SELECT = text(
    "SELECT plan_code, plan_name, subscription_status, features, limits, term_end, grace_seconds,"
    " export_when_restricted, mode, license, source_version FROM tenant_entitlements WHERE tenant_id = :t"
)


def _entitlements_dict(row: Any) -> dict[str, Any]:
    from app.entitlements.resolver import row_to_snapshot

    return row_to_snapshot(row)


async def get_entitlements(db: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any] | None:
    if await db.get(Tenant, tenant_id) is None:
        raise NotFoundError("Organization not found")
    await switch_tenant(db, tenant_id)
    try:
        row = (await db.execute(_ENTITLEMENTS_SELECT, {"t": tenant_id})).first()
    finally:
        await clear_tenant(db)
    await db.rollback()
    return _entitlements_dict(row) if row is not None else None


async def get_usage(db: AsyncSession, tenant_id: uuid.UUID) -> dict[str, Any]:
    """What the institution uses now, per limit key, plus head counts and the last staff sign-in.
    Counts only: no names, no e-mail addresses."""
    from app.entitlements.limits import usage_counts

    if await db.get(Tenant, tenant_id) is None:
        raise NotFoundError("Organization not found")
    await switch_tenant(db, tenant_id)
    try:
        usage = await usage_counts(db)
        last = (
            await db.execute(
                text(
                    "SELECT max(u.last_login_at) FROM users u JOIN tenant_memberships m"
                    " ON m.user_id = u.id WHERE m.status = 'active' AND m.user_type <> 'student'"
                )
            )
        ).scalar_one()
    finally:
        await clear_tenant(db)
    await db.rollback()
    return {
        "usage": usage,
        "active_students": int(usage.get("max_students", 0)),
        "active_staff": int(usage.get("max_staff", 0)),
        "last_staff_login_at": last.isoformat() if last is not None else None,
    }


async def put_entitlements(
    db: AsyncSession, tenant_id: uuid.UUID, body: s.EntitlementsIn
) -> tuple[dict[str, Any], bool]:
    """Upsert the plan snapshot. A push whose ``version`` is not newer than the stored one is
    ignored (returns the stored snapshot and ``applied = False``), so a late retry never undoes a
    newer plan change."""
    if await db.get(Tenant, tenant_id) is None:
        raise NotFoundError("Organization not found")
    await switch_tenant(db, tenant_id)
    applied = True
    try:
        current = (
            await db.execute(
                text(
                    "SELECT source_version FROM tenant_entitlements WHERE tenant_id = :t FOR UPDATE"
                ),
                {"t": tenant_id},
            )
        ).first()
        if current is not None and body.version <= current.source_version:
            applied = False
        else:
            await db.execute(
                text(
                    "INSERT INTO tenant_entitlements (tenant_id, plan_code, plan_name,"
                    " subscription_status, features, limits, term_end, grace_seconds,"
                    " export_when_restricted, mode, license, source_version)"
                    " VALUES (:t, :code, :name, :status, CAST(:features AS jsonb),"
                    " CAST(:limits AS jsonb), :term_end, :grace, :export, :mode, CAST(:license AS jsonb), :version)"
                    " ON CONFLICT (tenant_id) DO UPDATE SET plan_code = EXCLUDED.plan_code,"
                    " plan_name = EXCLUDED.plan_name,"
                    " subscription_status = EXCLUDED.subscription_status,"
                    " features = EXCLUDED.features, limits = EXCLUDED.limits,"
                    " term_end = EXCLUDED.term_end, grace_seconds = EXCLUDED.grace_seconds,"
                    " export_when_restricted = EXCLUDED.export_when_restricted,"
                    " mode = EXCLUDED.mode, license = EXCLUDED.license,"
                    " source_version = EXCLUDED.source_version,"
                    " updated_at = now()"
                ),
                {
                    "t": tenant_id,
                    "code": body.plan_code,
                    "name": body.plan_name,
                    "status": body.subscription_status,
                    "features": json.dumps({k: v.model_dump() for k, v in body.features.items()}),
                    "limits": json.dumps(body.limits),
                    "term_end": body.term_end,
                    "grace": body.grace_seconds,
                    "export": body.export_when_restricted,
                    "mode": body.mode,
                    "license": json.dumps(body.license),
                    "version": body.version,
                },
            )
            # Keep the legacy campus-limit row in step for screens that still read it. The campus
            # trigger itself follows the snapshot above (migration 0035); an unlimited campus limit
            # leaves the mirror as it was (the table has no NULL and no DELETE for the app role).
            campuses = body.limits.get("max_campuses")
            if campuses is not None:
                await db.execute(
                    text(
                        "INSERT INTO tenant_limits (tenant_id, max_campuses) VALUES (:t, :m) "
                        "ON CONFLICT (tenant_id) DO UPDATE SET max_campuses = EXCLUDED.max_campuses, "
                        "version = tenant_limits.version + 1, updated_at = now()"
                    ),
                    {"t": tenant_id, "m": max(0, min(campuses, 1000))},
                )
        row = (await db.execute(_ENTITLEMENTS_SELECT, {"t": tenant_id})).one()
    finally:
        await clear_tenant(db)
    await db.commit()
    return _entitlements_dict(row), applied


# ------------------------------------------------------------- invitation list and revoke
_STATE_OUT = {
    "invited": "pending",
    "invitation_expired": "expired",
    "active": "accepted",
    "suspended": "suspended",
}


async def list_admin_invitations(db: AsyncSession) -> s.InvitationList:
    """Every organization's administrators with the newest invitation of each (no tokens)."""
    tenants = [
        (t.id, t.name)
        for t in (await db.execute(select(Tenant).order_by(Tenant.created_at.desc()))).scalars()
    ]
    items: list[s.InvitationRow] = []
    for tenant_id, name in tenants:
        await switch_tenant(db, tenant_id)
        try:
            institution = await db.scalar(
                select(Institution).where(Institution.tenant_id == tenant_id)
            )
            code = institution.institution_code if institution else None
            admins = await _admins(db)
            latest = {
                row.user_id: row
                for row in (
                    await db.execute(
                        select(
                            UserInvitation.user_id,
                            UserInvitation.created_at,
                            UserInvitation.expires_at,
                            UserInvitation.accepted_at,
                        )
                        .distinct(UserInvitation.user_id)
                        .order_by(UserInvitation.user_id, UserInvitation.created_at.desc())
                    )
                ).all()
            }
        finally:
            await clear_tenant(db)
        for admin in admins:
            inv = latest.get(admin.user_id)
            items.append(
                s.InvitationRow(
                    organization_id=tenant_id,
                    organization_name=name,
                    organization_code=code,
                    user_id=admin.user_id,
                    full_name=admin.full_name,
                    email=admin.email,
                    state=_STATE_OUT[admin.state],
                    sent_at=inv.created_at if inv else None,
                    expires_at=inv.expires_at if inv else None,
                    accepted_at=inv.accepted_at if inv else None,
                )
            )
    return s.InvitationList(items=items)


async def revoke_admin_invitation(
    db: AsyncSession, tenant_id: uuid.UUID, user_id: uuid.UUID
) -> s.InvitationRevoked:
    """End the administrator's open invitation now: the link stops working at once. The account
    and everything else stay as they are; a new invitation can be issued afterwards."""
    if await db.get(Tenant, tenant_id) is None:
        raise NotFoundError("Organization not found")
    await switch_tenant(db, tenant_id)
    try:
        admin = next((a for a in await _admins(db) if a.user_id == user_id), None)
        if admin is None:
            raise NotFoundError("Administrator not found")
        if admin.state != "invited":
            raise BusinessRuleError(
                "There is no open invitation to revoke", code="NO_OPEN_INVITATION"
            )
        now = datetime.now(UTC)
        result = await db.execute(
            update(UserInvitation)
            .where(
                UserInvitation.user_id == user_id,
                UserInvitation.accepted_at.is_(None),
                UserInvitation.expires_at > now,
            )
            .values(expires_at=now)
        )
        revoked = int(result.rowcount or 0)  # type: ignore[attr-defined]
    finally:
        await clear_tenant(db)
    await db.commit()
    return s.InvitationRevoked(user_id=user_id, revoked=revoked)

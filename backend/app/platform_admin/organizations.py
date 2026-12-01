"""Super Admin organization and customer CRM administration.

Runs on the platform database role (ADR-0018), which cannot tell who is calling, so EVERY function
takes the `PlatformActor` produced by `require_platform_permission`.

Audit events carry structural identifiers, status words, and counts only: personal contact names,
phones, emails, and address fields are NEVER audited (ADR-0042).
"""

import uuid
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.core.exceptions import AppError
from app.core.pagination import PageParams, SortSpec
from app.database.platform import platform_session
from app.invitations import delivery as invitation_delivery
from app.invitations import management as invitation_mgmt
from app.platform_admin.actor import PlatformActor
from app.platform_admin.roles import like_pattern

ORGANIZATION_SORTABLE = {
    "created_at": "o.created_at",
    "name": "o.name",
    "code": "o.code",
    "status": "o.status",
    "type": "o.type",
    "max_workspaces": "o.max_workspaces",
}
ORGANIZATION_STATUS_FILTERS = ("ACTIVE", "SUSPENDED")

_LIST_ORGS = text(
    "SELECT o.id, o.name, o.code, o.type, o.status, o.max_workspaces,"
    " o.created_at, o.updated_at, o.version,"
    " (SELECT count(*) FROM workspaces w"
    "  WHERE w.organization_id = o.id AND w.deleted_at IS NULL) AS workspace_count,"
    " (SELECT count(*) FROM organization_memberships om"
    "  WHERE om.organization_id = o.id AND om.deleted_at IS NULL) AS member_count,"
    " cp.account_manager_id, u.full_name AS account_manager_name"
    " FROM organizations o"
    " LEFT JOIN customer_profiles cp ON cp.organization_id = o.id"
    " LEFT JOIN users u ON u.id = cp.account_manager_id"
    " WHERE o.deleted_at IS NULL"
)

_ONE_ORG = text(
    "SELECT o.id, o.name, o.code, o.type, o.status, o.provisioning_status,"
    " o.timezone, o.locale, o.date_format, o.website, o.description, o.logo_reference,"
    " o.max_workspaces, o.legal_name, o.registration_number, o.tax_id,"
    " o.registered_address_line1, o.registered_address_line2, o.registered_city,"
    " o.registered_state, o.registered_postal_code, o.country,"
    " o.primary_contact_name, o.primary_contact_designation, o.primary_contact_email,"
    " o.primary_contact_phone, o.primary_contact_alternate_phone,"
    " o.billing_same_as_registered, o.billing_address_line1, o.billing_address_line2,"
    " o.billing_city, o.billing_state, o.billing_postal_code, o.billing_country,"
    " o.billing_contact_name, o.billing_contact_email, o.billing_contact_phone,"
    " o.billing_currency, o.created_at, o.updated_at, o.version,"
    " (SELECT count(*) FROM workspaces w"
    "  WHERE w.organization_id = o.id AND w.deleted_at IS NULL) AS workspace_count,"
    " (SELECT count(*) FROM organization_memberships om"
    "  WHERE om.organization_id = o.id AND om.deleted_at IS NULL) AS member_count,"
    " (SELECT i.email FROM invitations i WHERE i.organization_id = o.id"
    "  AND i.scope = 'organization' ORDER BY i.created_at DESC LIMIT 1) AS admin_email,"
    " (SELECT i.status FROM invitations i WHERE i.organization_id = o.id"
    "  AND i.scope = 'organization' ORDER BY i.created_at DESC LIMIT 1) AS admin_invitation_status"
    " FROM organizations o"
    " WHERE o.id = :id AND o.deleted_at IS NULL"
)

_ONE_CRM = text(
    "SELECT cp.organization_id, cp.account_manager_id, u.full_name AS account_manager_name,"
    " cp.lead_source, cp.internal_notes, cp.created_at, cp.updated_at, cp.version"
    " FROM customer_profiles cp"
    " LEFT JOIN users u ON u.id = cp.account_manager_id"
    " WHERE cp.organization_id = :id"
)

_CHECK_PLATFORM_USER = text(
    "SELECT 1 FROM users WHERE id = :id AND account_type = 'PLATFORM' AND deleted_at IS NULL"
)

_ACTIVE_WORKSPACES_COUNT = text(
    "SELECT count(*) FROM workspaces WHERE organization_id = :org_id AND deleted_at IS NULL"
)

_LOCK_ORG = text(
    "SELECT id, status, version, max_workspaces, billing_same_as_registered,"
    " registered_address_line1, registered_address_line2, registered_city,"
    " registered_state, registered_postal_code, country FROM organizations"
    " WHERE id = :id AND deleted_at IS NULL FOR UPDATE"
)

_LOCK_CRM = text(
    "SELECT organization_id, version FROM customer_profiles WHERE organization_id = :id FOR UPDATE"
)


def _validate_account_manager(session: Session, manager_id: UUID | None) -> None:
    if manager_id is None:
        return
    row = session.execute(_CHECK_PLATFORM_USER, {"id": manager_id}).first()
    if row is None:
        raise AppError(
            422,
            "INVALID_ACCOUNT_MANAGER",
            "Account manager must be an active platform user",
            [{"field": "account_manager_id", "message": "User is not an active platform user"}],
        )


def _instantiate_org_admin_role(session: Session, org_id: UUID) -> UUID:
    """Instantiate organization admin role for a new organization from role_templates."""
    role_id = uuid.uuid4()
    # 1. Insert role (roles has no description column; query template by scope without role code)
    session.execute(
        text(
            "INSERT INTO roles (id, scope, organization_id, workspace_id, code, name, is_system)"
            " SELECT :role_id, 'organization', :org_id, NULL, rt.code, rt.name, false"
            " FROM role_templates rt"
            " WHERE rt.scope = 'organization'"
            " LIMIT 1"
        ),
        {"role_id": role_id, "org_id": org_id},
    )
    # 2. Copy permissions
    session.execute(
        text(
            "INSERT INTO role_permissions (role_id, permission_id)"
            " SELECT :role_id, rtp.permission_id"
            " FROM role_template_permissions rtp"
            " JOIN role_templates rt ON rt.id = rtp.template_id"
            " WHERE rt.scope = 'organization'"
            " ON CONFLICT DO NOTHING"
        ),
        {"role_id": role_id},
    )
    return role_id


def deprovision_previous_org_admins(
    session: Session,
    org_id: UUID,
    *,
    except_user_id: UUID | None = None,
    actor_user_id: UUID | None = None,
    reason: str = "successor_transfer",
    request_id: str | None = None,
    ip: str | None = None,
) -> list[UUID]:
    """Revoke previous organization admin memberships, role assignments, and sessions."""
    # Find all users who were accepted via organization-scoped invitations or hold org admin roles
    query = text(
        "SELECT DISTINCT i.accepted_by AS user_id FROM invitations i"
        " WHERE i.organization_id = :org_id AND i.scope = 'organization'"
        " AND i.status = 'ACCEPTED' AND i.accepted_by IS NOT NULL"
    )
    rows = session.execute(query, {"org_id": org_id}).fetchall()
    deprovisioned: list[UUID] = []

    for r in rows:
        uid = r.user_id
        if except_user_id is not None and uid == except_user_id:
            continue

        # 1. Revoke role assignments for this organization
        session.execute(
            text(
                "UPDATE role_assignments SET status = 'REVOKED', deleted_at = now(),"
                " updated_by = :actor"
                " WHERE organization_id = :org_id AND user_id = :uid AND deleted_at IS NULL"
            ),
            {"org_id": org_id, "uid": uid, "actor": actor_user_id},
        )

        # 2. Revoke organization memberships
        session.execute(
            text(
                "UPDATE organization_memberships SET status = 'REMOVED', deleted_at = now(),"
                " updated_by = :actor"
                " WHERE organization_id = :org_id AND user_id = :uid AND deleted_at IS NULL"
            ),
            {"org_id": org_id, "uid": uid, "actor": actor_user_id},
        )

        # 3. Revoke child workspace memberships
        session.execute(
            text(
                "UPDATE workspace_memberships SET status = 'REMOVED', deleted_at = now(),"
                " updated_by = :actor"
                " WHERE organization_id = :org_id AND user_id = :uid AND deleted_at IS NULL"
            ),
            {"org_id": org_id, "uid": uid, "actor": actor_user_id},
        )

        # 4. Revoke previous pending invitations for this user and organization
        session.execute(
            text(
                "UPDATE invitations SET status = 'REVOKED', revoked_at = now(), updated_by = :actor"
                " WHERE organization_id = :org_id AND accepted_by = :uid AND status = 'PENDING'"
            ),
            {"org_id": org_id, "uid": uid, "actor": actor_user_id},
        )

        # 5. Write audit event for deprovisioning
        write_audit_event(
            session,
            AuditEvent(
                action="organization.admin_deprovisioned",
                resource_type="user",
                resource_id=uid,
                actor_user_id=actor_user_id,
                organization_id=org_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"outcome": "deprovisioned", "reason": reason},
            ),
        )
        deprovisioned.append(uid)

    return deprovisioned


def create_organization(
    actor: PlatformActor,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Atomic organization creation, customer profile insertion, and admin invitation.

    Post-commit: enqueues invitation email. If email enqueue fails, writes an audit event
    and returns email_queued: False. Never returns invitation tokens or secrets.
    """
    org_id = uuid.uuid4()
    code = data["code"]
    admin_email = data["admin_email"].strip().lower()
    mgr_id = data.get("account_manager_id")

    delivery: invitation_mgmt.Delivery | None = None
    role_id: UUID | None = None

    with platform_session() as session:
        # Check active code uniqueness
        existing = session.execute(
            text("SELECT 1 FROM organizations WHERE code = :code AND deleted_at IS NULL"),
            {"code": code},
        ).first()
        if existing is not None:
            raise AppError(
                409,
                "ORGANIZATION_CODE_EXISTS",
                f"An organization with code '{code}' already exists",
                [{"field": "code", "message": "Code already taken"}],
            )

        # Validate account manager
        _validate_account_manager(session, mgr_id)

        # Check existing user account type for admin email (ADR-0024)
        user_row = session.execute(
            text("SELECT account_type FROM users WHERE email = :email AND deleted_at IS NULL"),
            {"email": admin_email},
        ).first()
        if user_row is not None and user_row.account_type != "TENANT":
            raise AppError(
                409,
                "INVITATION_NOT_POSSIBLE",
                "An invitation cannot be created for this email address",
            )

        # 1. Insert organization
        org_insert = text(
            "INSERT INTO organizations ("
            " id, name, code, type, status, provisioning_status, max_workspaces, billing_currency,"
            " timezone, locale, date_format, website, description, logo_reference,"
            " legal_name, registration_number, tax_id,"
            " registered_address_line1, registered_address_line2,"
            " registered_city, registered_state, registered_postal_code, country,"
            " primary_contact_name, primary_contact_designation, primary_contact_email,"
            " primary_contact_phone, primary_contact_alternate_phone,"
            " billing_same_as_registered, billing_address_line1, billing_address_line2,"
            " billing_city, billing_state, billing_postal_code, billing_country,"
            " billing_contact_name, billing_contact_email, billing_contact_phone,"
            " created_by, updated_by"
            ") VALUES ("
            " :id, :name, :code, :type, 'ACTIVE', 'READY', :max_workspaces, :billing_currency,"
            " :timezone, :locale, :date_format, :website, :description, :logo_reference,"
            " :legal_name, :registration_number, :tax_id,"
            " :registered_address_line1, :registered_address_line2,"
            " :registered_city, :registered_state, :registered_postal_code, :country,"
            " :primary_contact_name, :primary_contact_designation, :primary_contact_email,"
            " :primary_contact_phone, :primary_contact_alternate_phone,"
            " :billing_same_as_registered, :billing_address_line1, :billing_address_line2,"
            " :billing_city, :billing_state, :billing_postal_code, :billing_country,"
            " :billing_contact_name, :billing_contact_email, :billing_contact_phone,"
            " :actor_id, :actor_id"
            ")"
        )
        same_as = data.get("billing_same_as_registered", False)
        reg_l1 = data.get("registered_address_line1")
        reg_l2 = data.get("registered_address_line2")
        reg_city = data.get("registered_city")
        reg_state = data.get("registered_state")
        reg_zip = data.get("registered_postal_code")
        reg_country = data.get("country")
        b_l1 = reg_l1 if same_as else data.get("billing_address_line1")
        b_l2 = reg_l2 if same_as else data.get("billing_address_line2")
        b_city = reg_city if same_as else data.get("billing_city")
        b_state = reg_state if same_as else data.get("billing_state")
        b_zip = reg_zip if same_as else data.get("billing_postal_code")
        b_country = reg_country if same_as else data.get("billing_country")

        try:
            session.execute(
                org_insert,
                {
                    "id": org_id,
                    "name": data["name"],
                    "code": code,
                    "type": data["type"],
                    "max_workspaces": data.get("max_workspaces", 1),
                    "billing_currency": data["billing_currency"],
                    "timezone": data.get("timezone", "UTC"),
                    "locale": data.get("locale", "en"),
                    "date_format": data.get("date_format", "YYYY-MM-DD"),
                    "website": data.get("website"),
                    "description": data.get("description"),
                    "logo_reference": data.get("logo_reference"),
                    "legal_name": data.get("legal_name"),
                    "registration_number": data.get("registration_number"),
                    "tax_id": data.get("tax_id"),
                    "registered_address_line1": data.get("registered_address_line1"),
                    "registered_address_line2": data.get("registered_address_line2"),
                    "registered_city": data.get("registered_city"),
                    "registered_state": data.get("registered_state"),
                    "registered_postal_code": data.get("registered_postal_code"),
                    "country": data.get("country"),
                    "primary_contact_name": data.get("primary_contact_name"),
                    "primary_contact_designation": data.get("primary_contact_designation"),
                    "primary_contact_email": data.get("primary_contact_email"),
                    "primary_contact_phone": data.get("primary_contact_phone"),
                    "primary_contact_alternate_phone": data.get("primary_contact_alternate_phone"),
                    "billing_same_as_registered": same_as,
                    "billing_address_line1": b_l1,
                    "billing_address_line2": b_l2,
                    "billing_city": b_city,
                    "billing_state": b_state,
                    "billing_postal_code": b_zip,
                    "billing_country": b_country,
                    "billing_contact_name": data.get("billing_contact_name"),
                    "billing_contact_email": data.get("billing_contact_email"),
                    "billing_contact_phone": data.get("billing_contact_phone"),
                    "actor_id": actor.user_id,
                },
            )
        except IntegrityError as exc:
            msg = str(exc.orig) if exc.orig else ""
            if "uq_organizations_code_active" in msg or "organizations_code_key" in msg:
                raise AppError(
                    409,
                    "ORGANIZATION_CODE_EXISTS",
                    f"An organization with code '{code}' already exists",
                    [{"field": "code", "message": "Code already taken"}],
                ) from exc
            raise

        # 2. Insert customer_profiles row
        session.execute(
            text(
                "INSERT INTO customer_profiles"
                " (organization_id, account_manager_id, lead_source, internal_notes)"
                " VALUES (:org_id, :mgr_id, :lead_source, :notes)"
            ),
            {
                "org_id": org_id,
                "mgr_id": mgr_id,
                "lead_source": data.get("lead_source"),
                "notes": data.get("internal_notes"),
            },
        )

        # 3. Instantiate organization administrator role
        role_id = _instantiate_org_admin_role(session, org_id)

        # 4. Create admin invitation
        delivery = invitation_mgmt.create_invitation(
            session,
            target=invitation_mgmt.Target(
                scope="organization", organization_id=org_id, workspace_id=None
            ),
            email=admin_email,
            role_id=role_id,
            invited_by=actor.user_id,
            request_id=request_id,
            ip=ip,
        )

        # Audit event for organization creation (NO personal contact/address data per ADR-0042)
        write_audit_event(
            session,
            AuditEvent(
                action="organization.create",
                resource_type="organization",
                resource_id=org_id,
                actor_user_id=actor.user_id,
                organization_id=org_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"status": "ACTIVE", "scope": "organization", "outcome": "created"},
            ),
        )

    # Post-commit: enqueue invitation email
    email_queued = False
    if delivery is not None:
        email_queued = invitation_delivery.enqueue_invitation_email(
            delivery, initiated_by=actor.user_id
        )
        if not email_queued:
            # Audit failure visibly
            with platform_session() as audit_session:
                write_audit_event(
                    audit_session,
                    AuditEvent(
                        action="invitation.delivery_failed",
                        resource_type="invitation",
                        resource_id=delivery.invitation_id,
                        actor_user_id=actor.user_id,
                        organization_id=org_id,
                        request_id=request_id,
                        ip_address=ip,
                        after_values={"reason": "redis_unavailable"},
                    ),
                )

    return {
        "id": org_id,
        "name": data["name"],
        "code": code,
        "type": data["type"],
        "status": "ACTIVE",
        "version": 1,
        "max_workspaces": data.get("max_workspaces", 1),
        "billing_currency": data["billing_currency"],
        "admin_invitation_id": delivery.invitation_id if delivery else None,
        "email_queued": email_queued,
    }


def list_organizations(
    actor: PlatformActor,
    *,
    page: PageParams,
    sort: SortSpec,
    status: str | None = None,
    org_type: str | None = None,
    search: str | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """List organizations with search, filters, pagination, and sorting."""
    clauses = ["o.deleted_at IS NULL"]
    params: dict[str, Any] = {"limit": page.page_size, "offset": page.offset}

    if status:
        clauses.append("o.status = :status")
        params["status"] = status
    if org_type:
        clauses.append("o.type = :type")
        params["type"] = org_type
    if search:
        clauses.append("(o.name ILIKE :q ESCAPE '\\' OR o.code ILIKE :q ESCAPE '\\')")
        params["q"] = like_pattern(search)

    where = " AND ".join(clauses)
    order_col = ORGANIZATION_SORTABLE.get(sort.field, "o.created_at")
    direction = "DESC" if sort.order == "desc" else "ASC"

    # S608: `where` uses fixed fragments with bind params; `order_col` is allow-listed
    count_sql = f"SELECT count(*) FROM organizations o WHERE {where}"  # noqa: S608
    base_sql = _LIST_ORGS.text.replace("WHERE o.deleted_at IS NULL", f"WHERE {where}")
    query_sql = f"{base_sql} ORDER BY {order_col} {direction}, o.id LIMIT :limit OFFSET :offset"

    with platform_session() as session:
        total = session.execute(text(count_sql), params).scalar_one()
        rows = [dict(row._mapping) for row in session.execute(text(query_sql), params).all()]

    # pyrefly: ignore[bad-return]
    return rows, total


def get_organization(actor: PlatformActor, org_id: UUID) -> dict[str, Any]:
    with platform_session() as session:
        row = session.execute(_ONE_ORG, {"id": org_id}).first()
        if row is None:
            raise AppError(404, "ORGANIZATION_NOT_FOUND", "Organization not found")
        return dict(row._mapping)


def update_organization_profile(
    actor: PlatformActor,
    org_id: UUID,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Update profile and billing fields with optimistic locking on version."""
    expected_version = data["version"]
    delivery: invitation_mgmt.Delivery | None = None
    resend_invite = bool(data.get("resend_admin_invitation"))

    with platform_session() as session:
        locked = session.execute(_LOCK_ORG, {"id": org_id}).first()
        if locked is None:
            raise AppError(404, "ORGANIZATION_NOT_FOUND", "Organization not found")
        if locked.version != expected_version:
            raise AppError(
                409,
                "VERSION_CONFLICT",
                "The resource was modified by another request",
                [{"field": "version", "current_version": locked.version}],
            )

        # Check max_workspaces against active count if being updated
        if "max_workspaces" in data:
            new_mw = data["max_workspaces"]
            active_count = session.execute(
                _ACTIVE_WORKSPACES_COUNT, {"org_id": org_id}
            ).scalar_one()
            if new_mw < active_count:
                raise AppError(
                    409,
                    "WORKSPACE_LIMIT_BELOW_ACTIVE",
                    f"Cannot reduce max workspaces to {new_mw}: "
                    f"organization has {active_count} active workspaces",
                    [{"field": "max_workspaces", "current_active_workspaces": active_count}],
                )

        reg_fields = (
            "registered_address_line1",
            "registered_address_line2",
            "registered_city",
            "registered_state",
            "registered_postal_code",
            "country",
        )
        stored_same = bool(locked.billing_same_as_registered)
        sending_flag = "billing_same_as_registered" in data
        flag_val = data.get("billing_same_as_registered")

        if stored_same and any(f in data for f in reg_fields) and not sending_flag:
            raise AppError(
                422,
                "INVALID_BILLING_ADDRESS",
                "Registered address changed while billing_same_as_registered is true; "
                "provide billing_same_as_registered: true to re-sync or false to detach",
                [{"field": "billing_same_as_registered", "message": "Explicit decision required"}],
            )

        if flag_val is True:
            data["billing_address_line1"] = data.get(
                "registered_address_line1", locked.registered_address_line1
            )
            data["billing_address_line2"] = data.get(
                "registered_address_line2", locked.registered_address_line2
            )
            data["billing_city"] = data.get("registered_city", locked.registered_city)
            data["billing_state"] = data.get("registered_state", locked.registered_state)
            data["billing_postal_code"] = data.get(
                "registered_postal_code", locked.registered_postal_code
            )
            data["billing_country"] = data.get("country", locked.country)

        set_clauses: list[str] = [
            "version = version + 1",
            "updated_at = now()",
            "updated_by = :actor_id",
        ]
        params: dict[str, Any] = {"id": org_id, "actor_id": actor.user_id}

        updatable = (
            "name",
            "type",
            "max_workspaces",
            "timezone",
            "locale",
            "date_format",
            "website",
            "description",
            "logo_reference",
            "legal_name",
            "registration_number",
            "tax_id",
            "registered_address_line1",
            "registered_address_line2",
            "registered_city",
            "registered_state",
            "registered_postal_code",
            "country",
            "primary_contact_name",
            "primary_contact_designation",
            "primary_contact_email",
            "primary_contact_phone",
            "primary_contact_alternate_phone",
            "billing_same_as_registered",
            "billing_address_line1",
            "billing_address_line2",
            "billing_city",
            "billing_state",
            "billing_postal_code",
            "billing_country",
            "billing_contact_name",
            "billing_contact_email",
            "billing_contact_phone",
            "billing_currency",
        )
        for field in updatable:
            if field in data:
                set_clauses.append(f"{field} = :{field}")
                params[field] = data[field]

        # S608: set_clauses are built from allow-listed tuple; values are bind params
        update_sql = f"UPDATE organizations SET {', '.join(set_clauses)} WHERE id = :id"  # noqa: S608
        try:
            session.execute(text(update_sql), params)
        except DBAPIError as exc:
            msg = str(exc.orig) if exc.orig else ""
            if "check_violation" in msg and "max_workspaces" in msg:
                raise AppError(
                    409,
                    "WORKSPACE_LIMIT_BELOW_ACTIVE",
                    "Cannot reduce max_workspaces below active workspace count",
                ) from exc
            raise

        # Check for Initial Administrator email update and/or resend invitation
        new_admin_email = data.get("admin_email")
        resend_invite = bool(data.get("resend_admin_invitation"))
        revoke_previous_admin = bool(data.get("revoke_previous_admin"))
        if new_admin_email:
            new_admin_email = new_admin_email.strip().lower()

            if revoke_previous_admin:
                # Immediate deprovisioning requested by Super Admin
                deprovision_previous_org_admins(
                    session,
                    org_id,
                    actor_user_id=actor.user_id,
                    reason="immediate_super_admin_revoke",
                    request_id=request_id,
                    ip=ip,
                )

            # Fetch latest invitation for this org
            latest_inv = session.execute(
                text(
                    "SELECT id, email, status, role_id FROM invitations"
                    " WHERE organization_id = :org_id AND scope = 'organization'"
                    " ORDER BY created_at DESC LIMIT 1 FOR UPDATE"
                ),
                {"org_id": org_id},
            ).first()

            if latest_inv:
                email_changed = latest_inv.email.lower() != new_admin_email
                if email_changed:
                    if latest_inv.status == "PENDING":
                        # Revoke previous pending invitation
                        session.execute(
                            text(
                                "UPDATE invitations SET status = 'REVOKED', revoked_at = now(),"
                                " updated_by = :actor"
                                " WHERE id = :id AND status = 'PENDING'"
                            ),
                            {"id": latest_inv.id, "actor": actor.user_id},
                        )
                    # Issue a fresh invitation for new admin email
                    delivery = invitation_mgmt.create_invitation(
                        session,
                        target=invitation_mgmt.Target(
                            scope="organization", organization_id=org_id, workspace_id=None
                        ),
                        email=new_admin_email,
                        role_id=latest_inv.role_id,
                        invited_by=actor.user_id,
                        request_id=request_id,
                        ip=ip,
                    )
                elif resend_invite and latest_inv.status == "PENDING":
                    # Email didn't change, but user explicitly asked to resend
                    delivery = invitation_mgmt.renew_invitation(
                        session,
                        invitation_id=latest_inv.id,
                        actor=actor.user_id,
                        request_id=request_id,
                        ip=ip,
                    )
            else:
                # No previous invitation found; find org admin role and create fresh invite
                admin_role_id = session.execute(
                    text(
                        "SELECT id FROM roles"
                        " WHERE organization_id = :org_id AND scope = 'organization' LIMIT 1"
                    ),
                    {"org_id": org_id},
                ).scalar_one_or_none()
                if admin_role_id is None:
                    admin_role_id = _instantiate_org_admin_role(session, org_id)

                delivery = invitation_mgmt.create_invitation(
                    session,
                    target=invitation_mgmt.Target(
                        scope="organization", organization_id=org_id, workspace_id=None
                    ),
                    email=new_admin_email,
                    role_id=admin_role_id,
                    invited_by=actor.user_id,
                    request_id=request_id,
                    ip=ip,
                )

        # Audit event records status and outcome, NO personal values (ADR-0042)
        after_vals: dict[str, Any] = {"status": locked.status, "outcome": "updated"}
        if flag_val is True:
            after_vals["method"] = "billing_synced"

        write_audit_event(
            session,
            AuditEvent(
                action="organization.update",
                resource_type="organization",
                resource_id=org_id,
                actor_user_id=actor.user_id,
                organization_id=org_id,
                request_id=request_id,
                ip_address=ip,
                after_values=after_vals,
            ),
        )

    # Post-commit: enqueue invitation email outside database session if requested
    if delivery is not None and resend_invite:
        invitation_delivery.enqueue_invitation_email(delivery, initiated_by=actor.user_id)

    return get_organization(actor, org_id)


def suspend_organization(
    actor: PlatformActor,
    org_id: UUID,
    *,
    reason: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    with platform_session() as session:
        locked = session.execute(_LOCK_ORG, {"id": org_id}).first()
        if locked is None:
            raise AppError(404, "ORGANIZATION_NOT_FOUND", "Organization not found")
        if locked.status == "SUSPENDED":
            raise AppError(
                409, "ORGANIZATION_ALREADY_SUSPENDED", "Organization is already suspended"
            )

        session.execute(
            text(
                "UPDATE organizations SET status = 'SUSPENDED', version = version + 1,"
                " updated_at = now(), updated_by = :actor WHERE id = :id"
            ),
            {"id": org_id, "actor": actor.user_id},
        )

        write_audit_event(
            session,
            AuditEvent(
                action="organization.suspend",
                resource_type="organization",
                resource_id=org_id,
                actor_user_id=actor.user_id,
                organization_id=org_id,
                request_id=request_id,
                ip_address=ip,
                before_values={"status": "ACTIVE"},
                after_values={"status": "SUSPENDED"},
                reason=reason,
            ),
        )

    return get_organization(actor, org_id)


def activate_organization(
    actor: PlatformActor,
    org_id: UUID,
    *,
    reason: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    with platform_session() as session:
        locked = session.execute(_LOCK_ORG, {"id": org_id}).first()
        if locked is None:
            raise AppError(404, "ORGANIZATION_NOT_FOUND", "Organization not found")
        if locked.status == "ACTIVE":
            raise AppError(409, "ORGANIZATION_ALREADY_ACTIVE", "Organization is already active")

        session.execute(
            text(
                "UPDATE organizations SET status = 'ACTIVE', version = version + 1,"
                " updated_at = now(), updated_by = :actor WHERE id = :id"
            ),
            {"id": org_id, "actor": actor.user_id},
        )

        write_audit_event(
            session,
            AuditEvent(
                action="organization.activate",
                resource_type="organization",
                resource_id=org_id,
                actor_user_id=actor.user_id,
                organization_id=org_id,
                request_id=request_id,
                ip_address=ip,
                before_values={"status": "SUSPENDED"},
                after_values={"status": "ACTIVE"},
                reason=reason,
            ),
        )

    return get_organization(actor, org_id)


def get_crm_profile(actor: PlatformActor, org_id: UUID) -> dict[str, Any]:
    with platform_session() as session:
        row = session.execute(_ONE_CRM, {"id": org_id}).first()
        if row is None:
            # Check if org exists
            org = session.execute(
                text("SELECT id FROM organizations WHERE id = :id AND deleted_at IS NULL"),
                {"id": org_id},
            ).first()
            if org is None:
                raise AppError(404, "ORGANIZATION_NOT_FOUND", "Organization not found")
            raise AppError(404, "CUSTOMER_PROFILE_NOT_FOUND", "Customer profile not found")
        return dict(row._mapping)


def update_crm_profile(
    actor: PlatformActor,
    org_id: UUID,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    expected_version = data["version"]
    mgr_id = data.get("account_manager_id")

    with platform_session() as session:
        locked = session.execute(_LOCK_CRM, {"id": org_id}).first()
        if locked is None:
            # Check if org exists
            org = session.execute(
                text("SELECT id FROM organizations WHERE id = :id AND deleted_at IS NULL"),
                {"id": org_id},
            ).first()
            if org is None:
                raise AppError(404, "ORGANIZATION_NOT_FOUND", "Organization not found")
            raise AppError(404, "CUSTOMER_PROFILE_NOT_FOUND", "Customer profile not found")

        if locked.version != expected_version:
            raise AppError(
                409,
                "VERSION_CONFLICT",
                "The resource was modified by another request",
                [{"field": "version", "current_version": locked.version}],
            )

        if "account_manager_id" in data:
            _validate_account_manager(session, mgr_id)

        update_crm = text(
            "UPDATE customer_profiles SET"
            " version = version + 1,"
            " updated_at = now(),"
            " account_manager_id = CASE WHEN :set_mgr THEN :mgr_id ELSE account_manager_id END,"
            " lead_source = CASE WHEN :set_lead THEN :lead_source ELSE lead_source END,"
            " internal_notes = CASE WHEN :set_notes THEN :internal_notes ELSE internal_notes END"
            " WHERE organization_id = :id"
        )
        session.execute(
            update_crm,
            {
                "id": org_id,
                "set_mgr": "account_manager_id" in data,
                "mgr_id": mgr_id,
                "set_lead": "lead_source" in data,
                "lead_source": data.get("lead_source"),
                "set_notes": "internal_notes" in data,
                "internal_notes": data.get("internal_notes"),
            },
        )

        write_audit_event(
            session,
            AuditEvent(
                action="customer_profile.update",
                resource_type="customer_profile",
                resource_id=org_id,
                actor_user_id=actor.user_id,
                organization_id=org_id,
                request_id=request_id,
                ip_address=ip,
                after_values={"outcome": "updated"},
            ),
        )

    return get_crm_profile(actor, org_id)


def delete_organization(
    actor: PlatformActor,
    org_id: UUID,
    *,
    request_id: str | None = None,
    ip: str | None = None,
) -> dict[str, Any]:
    """Soft delete an organization (ADR-0020).

    Rows are kept (the append-only audit trail references the organization and the platform
    role holds no DELETE privilege). The organization is marked deleted and INACTIVE, which
    cuts tenant access at once (workspace access requires an ACTIVE organization), and its
    outstanding invitations are revoked so nobody can still accept one.
    """
    with platform_session() as session:
        org = session.execute(
            text(
                "SELECT id, code, status FROM organizations"
                " WHERE id = :id AND deleted_at IS NULL FOR UPDATE"
            ),
            {"id": org_id},
        ).first()
        if org is None:
            raise AppError(404, "ORGANIZATION_NOT_FOUND", "Organization not found")

        session.execute(
            text(
                "UPDATE invitations SET status = 'REVOKED', revoked_at = now(),"
                " updated_by = :actor"
                " WHERE organization_id = :org_id AND status = 'PENDING'"
            ),
            {"org_id": org_id, "actor": actor.user_id},
        )
        session.execute(
            text(
                "UPDATE organizations SET status = 'INACTIVE', deleted_at = now(),"
                " version = version + 1, updated_at = now(), updated_by = :actor"
                " WHERE id = :org_id"
            ),
            {"org_id": org_id, "actor": actor.user_id},
        )

        write_audit_event(
            session,
            AuditEvent(
                action="organization.delete",
                resource_type="organization",
                resource_id=org_id,
                actor_user_id=actor.user_id,
                organization_id=org_id,
                request_id=request_id,
                ip_address=ip,
                before_values={"status": org.status},
                after_values={"outcome": "soft_deleted", "status": "INACTIVE"},
            ),
        )

    return {"deleted": True, "organization_id": str(org_id)}

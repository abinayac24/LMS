# ruff: noqa: E501, S101, S608  (column names in the dynamic UPDATEs come from fixed allow-lists)
"""Super Admin organization and customer CRM administration.

An organization IS an LMS tenant. This module therefore keeps two kinds of data in two places:

* the institution itself (name, type, status, timezone, public profile, campus limit, first
  administrator) lives in the LMS and is read and written ONLY through the signed internal link
  (`lms_client`), so every rule of the institution app applies and no LMS table is touched here;
* what only the platform may see (tax and registration ids, contacts, billing, CRM notes, the
  account manager) lives in the `platform` schema (`organization_profiles`, `customer_profiles`).

The function names and the shape of what they return are the reference console's, so its pages work
unchanged. Differences: "workspaces" became "campuses" (`max_campuses`, `active_campuses`), and an
organization cannot be deleted (suspend it instead).

Runs on the platform database role, which cannot tell who is calling, so EVERY function takes the
`PlatformActor` produced by `require_platform_permission`. Audit events carry structural identifiers,
status words and counts only: personal contact names, phones, emails and addresses are NEVER audited
(ADR-0042).
"""

import re
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.core.exceptions import AppError
from app.core.pagination import PageParams, SortSpec
from app.database.platform import platform_session
from app.platform_admin import (
    entitlements,
    institution_mail,
    lifecycle,
    lms_client,
    overview,
)
from app.platform_admin.actor import PlatformActor

ORGANIZATION_SORTABLE = {
    "created_at": "created_at",
    "name": "name",
    "status": "status",
}
ORGANIZATION_STATUS_FILTERS = ("ACTIVE", "SUSPENDED")

# The reference form's five types -> the LMS's five. The operator's choice is kept in
# organization_profiles.organization_type; this is only what the institution app understands.
LMS_TYPE = {
    "CORPORATE": "other",
    "UNIVERSITY": "university",
    "EDUCATION_GROUP": "other",
    "SINGLE_INSTITUTION": "college",
    "TRAINING_PROVIDER": "institute",
}
_STATUS_OUT = {
    "active": "ACTIVE",
    "pending": "ACTIVE",
    "suspended": "SUSPENDED",
    "archived": "SUSPENDED",
}
_STATUS_IN = {"ACTIVE": "active", "SUSPENDED": "suspended"}
_INVITE_OUT = {
    "invited": "PENDING",
    "invitation_expired": "EXPIRED",
    "active": "ACCEPTED",
    "suspended": "REVOKED",
}
_COUNTRY_CODE = re.compile(r"^[A-Za-z]{2}$")

# organization_profiles columns the console edits directly (all platform-only)
_PLATFORM_COLUMNS = (
    "date_format",
    "logo_reference",
    "registration_number",
    "tax_id",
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
    "country",
)
# console field -> LMS institution profile field
_LMS_PROFILE = {
    "legal_name": "legal_name",
    "website": "website_url",
    "description": "description",
    "primary_contact_email": "primary_email",
    "primary_contact_phone": "primary_phone",
    "registered_address_line1": "address_line_1",
    "registered_address_line2": "address_line_2",
    "registered_city": "city",
    "registered_state": "state_region",
    "registered_postal_code": "postal_code",
    "locale": "locale",
}
_REGISTERED_TO_BILLING = {
    "registered_address_line1": "billing_address_line1",
    "registered_address_line2": "billing_address_line2",
    "registered_city": "billing_city",
    "registered_state": "billing_state",
    "registered_postal_code": "billing_postal_code",
    "country": "billing_country",
}

_PROFILE_ROW = text("SELECT * FROM organization_profiles WHERE organization_id = :id")
_CRM_ROW = text(
    "SELECT cp.organization_id, cp.account_manager_id, u.full_name AS account_manager_name,"
    " cp.lead_source, cp.internal_notes, cp.created_at, cp.updated_at, cp.version"
    " FROM customer_profiles cp"
    " LEFT JOIN users u ON u.id = cp.account_manager_id"
    " WHERE cp.organization_id = :id"
)
_CHECK_PLATFORM_USER = text(
    "SELECT 1 FROM users WHERE id = :id AND account_type = 'PLATFORM' AND deleted_at IS NULL"
)


# --------------------------------------------------------------------------- helpers
def _validate_account_manager(session: Session, manager_id: UUID | None) -> None:
    if manager_id is None:
        return
    if session.execute(_CHECK_PLATFORM_USER, {"id": manager_id}).first() is None:
        raise AppError(
            422,
            "INVALID_ACCOUNT_MANAGER",
            "Account manager must be an active platform user",
            [{"field": "account_manager_id", "message": "Not a platform user"}],
        )


def _ensure_rows(session: Session, org_id: UUID) -> None:
    """Both platform-side rows exist for every organization (created lazily for any that predates
    the console, e.g. one made directly in the institution app)."""
    session.execute(
        text(
            "INSERT INTO organization_profiles (organization_id) VALUES (:id) ON CONFLICT DO NOTHING"
        ),
        {"id": org_id},
    )
    session.execute(
        text("INSERT INTO customer_profiles (organization_id) VALUES (:id) ON CONFLICT DO NOTHING"),
        {"id": org_id},
    )


def _audit(
    session: Session,
    actor: PlatformActor,
    action: str,
    org_id: UUID,
    *,
    request_id: str | None,
    ip: str | None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    reason: str | None = None,
) -> None:
    write_audit_event(
        session,
        AuditEvent(
            action=action,
            resource_type="organization",
            resource_id=org_id,
            actor_user_id=actor.user_id,
            organization_id=org_id,
            request_id=request_id,
            ip_address=ip,
            before_values=before,
            after_values=after,
            reason=reason,
        ),
    )


def _lms_profile_payload(data: dict[str, Any]) -> dict[str, Any]:
    """The institution-facing fields of a console form, in the LMS's names."""
    out: dict[str, Any] = {}
    for console_name, lms_name in _LMS_PROFILE.items():
        if console_name in data:
            out[lms_name] = data[console_name]
    if "country" in data:
        value = data["country"]
        out["country_code"] = (
            value.upper()
            if isinstance(value, str) and _COUNTRY_CODE.fullmatch(value.strip())
            else None
        )
    return out


def _sync_billing(data: dict[str, Any], current_registered: dict[str, Any]) -> None:
    """billing_same_as_registered copies the registered address, as the reference does."""
    if data.get("billing_same_as_registered") is True:
        for reg, bill in _REGISTERED_TO_BILLING.items():
            data[bill] = data.get(reg, current_registered.get(reg))


def _assemble(lms: dict[str, Any], profile: Any, crm: Any | None = None) -> dict[str, Any]:
    """One organization in the shape the console UI expects."""
    p = dict(profile._mapping) if profile is not None else {}
    lp = lms.get("profile") or {}
    out: dict[str, Any] = {
        "id": lms["id"],
        "name": lms["name"],
        "code": lms.get("code") or lms["slug"].upper(),
        "type": p.get("organization_type") or "SINGLE_INSTITUTION",
        "status": _STATUS_OUT.get(lms["status"], "ACTIVE"),
        "provisioning_status": "READY",
        "max_campuses": lms.get("max_campuses"),
        "active_campuses": lms.get("campus_count", 0),
        "member_count": lms.get("member_count", 0),
        "created_at": lms["created_at"],
        "updated_at": p.get("updated_at") or lms["created_at"],
        "version": p.get("version", 1),
    }
    if "timezone" in lms:  # detail only
        out.update(
            timezone=lms["timezone"],
            locale=lp.get("locale") or "en",
            date_format=p.get("date_format") or "YYYY-MM-DD",
            website=lp.get("website_url"),
            description=lp.get("description"),
            logo_reference=p.get("logo_reference"),
            legal_name=lp.get("legal_name"),
            registration_number=p.get("registration_number"),
            tax_id=p.get("tax_id"),
            registered_address_line1=lp.get("address_line_1"),
            registered_address_line2=lp.get("address_line_2"),
            registered_city=lp.get("city"),
            registered_state=lp.get("state_region"),
            registered_postal_code=lp.get("postal_code"),
            country=p.get("country") or lp.get("country_code"),
            primary_contact_name=p.get("primary_contact_name"),
            primary_contact_designation=p.get("primary_contact_designation"),
            primary_contact_email=p.get("primary_contact_email") or lp.get("primary_email"),
            primary_contact_phone=p.get("primary_contact_phone") or lp.get("primary_phone"),
            primary_contact_alternate_phone=p.get("primary_contact_alternate_phone"),
            billing_same_as_registered=p.get("billing_same_as_registered", False),
            billing_address_line1=p.get("billing_address_line1"),
            billing_address_line2=p.get("billing_address_line2"),
            billing_city=p.get("billing_city"),
            billing_state=p.get("billing_state"),
            billing_postal_code=p.get("billing_postal_code"),
            billing_country=p.get("billing_country"),
            billing_contact_name=p.get("billing_contact_name"),
            billing_contact_email=p.get("billing_contact_email"),
            billing_contact_phone=p.get("billing_contact_phone"),
            billing_currency=p.get("billing_currency") or "USD",
            admin_email=lms.get("admin_email"),
            admin_invitation_status=_INVITE_OUT.get(lms.get("admin_state") or ""),
            created_by=p.get("created_by"),
            updated_by=p.get("updated_by"),
        )
    if crm is not None:
        out.update(
            account_manager_id=crm.account_manager_id,
            account_manager_name=crm.account_manager_name,
        )
    return out


def _send_invitation(invite: dict[str, Any], organization: str) -> bool:
    from datetime import datetime

    return institution_mail.send_admin_invitation(
        to=invite["email"],
        full_name=invite["full_name"],
        organization=organization,
        slug=invite["slug"],
        token=invite["token"],
        expires_at=datetime.fromisoformat(invite["expires_at"].replace("Z", "+00:00")),
    )


# ---------------------------------------------------------------------------- creation
def create_organization(
    actor: PlatformActor,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Create the tenant in the LMS (atomic there: tenant, roles, institution, campus limit, first
    administrator, invitation), then record the commercial / CRM data here and e-mail the
    invitation. Never returns the invitation token."""
    code = data["code"]
    plan_id: UUID | None = data.get("plan_id")
    with platform_session() as session:
        _validate_account_manager(session, data.get("account_manager_id"))
        if plan_id is not None:  # refuse BEFORE the institution is created in the LMS
            entitlements.require_assignable_plan(session, plan_id)

    payload: dict[str, Any] = {
        "name": data["name"],
        "code": code,
        "type": LMS_TYPE[data["type"]],
        "timezone": data.get("timezone") or "UTC",
        "max_campuses": data["max_campuses"],
        "admin_email": data["admin_email"].strip().lower(),
        "admin_full_name": data["admin_full_name"],
        **{k: v for k, v in _lms_profile_payload(data).items() if v is not None},
    }
    created = lms_client.create_organization(payload)  # raises AppError with the LMS's own reason
    org = created["organization"]
    org_id = UUID(org["id"])

    platform_values = {c: data.get(c) for c in _PLATFORM_COLUMNS if data.get(c) is not None}
    _sync_billing(platform_values, data)
    with platform_session() as session:
        _ensure_rows(session, org_id)
        sets = {
            **platform_values,
            "organization_type": data["type"],
            "created_by": actor.user_id,
        }
        session.execute(
            text(
                "UPDATE organization_profiles SET "
                + ", ".join(f"{c} = :{c}" for c in sets)
                + " WHERE organization_id = :id"
            ),
            {"id": org_id, **sets},
        )
        session.execute(
            text(
                "UPDATE customer_profiles SET account_manager_id = :mgr, lead_source = :lead,"
                " internal_notes = :notes WHERE organization_id = :id"
            ),
            {
                "id": org_id,
                "mgr": data.get("account_manager_id"),
                "lead": data.get("lead_source"),
                "notes": data.get("internal_notes"),
            },
        )
        _audit(
            session,
            actor,
            "organization.create",
            org_id,
            request_id=request_id,
            ip=ip,
            after={
                "status": "ACTIVE",
                "max_campuses": data["max_campuses"],
                "outcome": "created",
            },
        )
        if plan_id is not None:
            plan_audit = entitlements.set_plan(
                session,
                org_id,
                plan_id,
                actor_id=actor.user_id,
                license_reason="org_created_with_plan",
                org_code=code,
            )
            _audit(
                session,
                actor,
                "subscription.plan_assigned",
                org_id,
                request_id=request_id,
                ip=ip,
                after={
                    "plan_code": _plan_code(session, plan_id),
                    "outcome": plan_audit["outcome"],
                },
            )
    entitlements_pushed = _push_entitlements(org_id) if plan_id is not None else None

    invitation = created["invitation"]
    emailed = _send_invitation(invitation, org["name"])
    with platform_session() as session:
        _audit(
            session,
            actor,
            "invitation.sent" if emailed else "invitation.delivery_failed",
            org_id,
            request_id=request_id,
            ip=ip,
            after={"delivered": emailed},
        )
    # The shape the console UI declares (`CreateOrganizationResponse`): `organization` + `invitation`.
    # Identifiers are strings so the result can be stored for idempotent replay as is.
    created_at = org.get("created_at")
    return {
        "organization": {
            "id": str(org_id),
            "name": data["name"],
            "code": code,
            "type": data["type"],
            "status": "ACTIVE",
            "provisioning_status": "READY",
            "version": 1,
            "max_campuses": data["max_campuses"],
            "active_campuses": 0,
            "billing_currency": data.get("billing_currency", "USD"),
            "created_at": created_at,
            "updated_at": created_at,
        },
        "invitation": {
            "id": str(invitation["user_id"]),
            "email": data["admin_email"].strip().lower(),
            "role": "institution_admin",
            "email_queued": emailed,
        },
        # None: no plan chosen; False: chosen but the institution app could not be reached yet
        "entitlements_pushed": entitlements_pushed,
    }


def _plan_code(session: Session, plan_id: UUID) -> str:
    return str(
        session.execute(text("SELECT code FROM plans WHERE id = :id"), {"id": plan_id}).scalar_one()
    )


def _push_entitlements(org_id: UUID) -> bool:
    """Send the plan to the institution app. A failure never undoes the commercial change: the
    subscription is saved here and `Apply` / the next change pushes it again."""
    try:
        return entitlements.push_organization(org_id)
    except AppError:
        return False


# ------------------------------------------------------------------------------ reading
def list_organizations(
    actor: PlatformActor,
    *,
    page: PageParams,
    sort: SortSpec,
    status: str | None = None,
    org_type: str | None = None,
    search: str | None = None,
    attention: str | None = None,
) -> tuple[list[dict[str, Any]], int]:
    ids: list[str] | None = None
    flagged = overview.attention_map()
    if attention:
        ids = [o for o, f in flagged.items() if attention == "any" or attention in f]
    if org_type:
        with platform_session() as session:
            typed = [
                str(r.organization_id)
                for r in session.execute(
                    text(
                        "SELECT organization_id FROM organization_profiles WHERE organization_type = :t"
                    ),
                    {"t": org_type},
                )
            ]
        ids = typed if ids is None else [i for i in ids if i in set(typed)]
    if ids is not None and not ids:
        return [], 0
    result = lms_client.list_organizations(
        q=search,
        status=_STATUS_IN.get(status or ""),
        page=page.page,
        page_size=page.page_size,
        sort=sort.field if sort.field in ORGANIZATION_SORTABLE else "created_at",
        order="desc" if sort.order == "desc" else "asc",
        ids=",".join(ids) if ids is not None else None,
    )
    items = result["items"]
    if not items:
        return [], result["total"]
    with platform_session() as session:
        profiles = {
            str(r.organization_id): r
            for r in session.execute(
                text("SELECT * FROM organization_profiles WHERE organization_id = ANY(:ids)"),
                {"ids": [UUID(i["id"]) for i in items]},
            )
        }
        crm = {
            str(r.organization_id): r
            for r in session.execute(
                text(
                    "SELECT cp.organization_id, cp.account_manager_id, u.full_name AS account_manager_name"
                    " FROM customer_profiles cp LEFT JOIN users u ON u.id = cp.account_manager_id"
                    " WHERE cp.organization_id = ANY(:ids)"
                ),
                {"ids": [UUID(i["id"]) for i in items]},
            )
        }
        org_uuids = [UUID(i["id"]) for i in items]
        plans_by_org = entitlements.subscription_summaries(session, org_uuids)
        for org_key, state in lifecycle.states_for(session, org_uuids).items():
            plans_by_org[org_key]["state"] = state
    rows = []
    for i in items:
        row = _assemble(i, profiles.get(i["id"]), crm.get(i["id"]))
        row["subscription"] = plans_by_org.get(i["id"])
        row["attention"] = flagged.get(i["id"], [])
        rows.append(row)
    return rows, result["total"]


def get_organization(actor: PlatformActor, org_id: UUID) -> dict[str, Any]:
    lms = lms_client.get_organization(org_id)  # 404 from the LMS becomes ORGANIZATION_NOT_FOUND
    with platform_session() as session:
        _ensure_rows(session, org_id)
        profile = session.execute(_PROFILE_ROW, {"id": org_id}).first()
        crm = session.execute(_CRM_ROW, {"id": org_id}).first()
        subscription = entitlements.subscription_summary(session, org_id)
        if subscription is not None:
            subscription["state"] = lifecycle.states_for(session, [org_id]).get(str(org_id))
    out = _assemble(lms, profile, crm)
    out["subscription"] = subscription
    return out


# --------------------------------------------------------------------------- changes
def update_organization_profile(
    actor: PlatformActor,
    org_id: UUID,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    """Update profile, billing and limit with optimistic locking on the platform profile version.

    Fields shared with the institution (name, website, address ...) are written to the LMS only when
    the form sent them, so a value the institution admin changed on 5173 is never overwritten by an
    unrelated edit."""
    data = dict(data)
    plan_id: UUID | None = data.pop("plan_id", None)
    current = lms_client.get_organization(org_id)
    with platform_session() as session:
        _ensure_rows(session, org_id)
        if plan_id is not None:
            entitlements.require_assignable_plan(session, plan_id)
        row = session.execute(
            text(
                "SELECT version FROM organization_profiles WHERE organization_id = :id FOR UPDATE"
            ),
            {"id": org_id},
        ).first()
        assert row is not None
        if row.version != data["version"]:
            raise AppError(
                409,
                "VERSION_CONFLICT",
                "The resource was modified by another request",
                [{"field": "version", "current_version": row.version}],
            )

    # Administrator step FIRST and atomic in the LMS: a refused change (e-mail already registered,
    # conflicting choices ...) leaves the whole edit unsaved instead of half applied.
    # Rules: an invitation is produced ONLY by `resend_admin_invitation`; `revoke_previous_admin`
    # suspends every administrator that existed before this save (with or without an e-mail change).
    admin_result: dict[str, Any] | None = None
    new_admin = (data.get("admin_email") or "").strip().lower()
    send_invitation = bool(data.get("resend_admin_invitation"))
    revoke_current = bool(data.get("revoke_previous_admin"))
    known = [a["email"].lower() for a in current.get("admins", [])]
    if (new_admin and new_admin not in known) or send_invitation or revoke_current:
        change: dict[str, Any] = {
            "send_invitation": send_invitation,
            "revoke_current": revoke_current,
        }
        if new_admin:
            name = data.get("admin_full_name") or new_admin.split("@")[0].replace(".", " ").title()
            change["admin_email"] = new_admin
            change["admin_full_name"] = name if len(name) >= 2 else new_admin
        admin_result = lms_client.admin_change(org_id, change)

    if "max_campuses" in data and data["max_campuses"] != current.get("max_campuses"):
        lms_client.set_limits(org_id, data["max_campuses"])  # refuses a limit below current usage

    lms_changes: dict[str, Any] = _lms_profile_payload(data)
    for field in ("name", "timezone"):
        if data.get(field) is not None:
            lms_changes[field] = data[field]
    if data.get("type") is not None:
        lms_changes["type"] = LMS_TYPE[data["type"]]
    if lms_changes:
        lms_client.update_organization(org_id, lms_changes)

    platform_values = {c: data[c] for c in _PLATFORM_COLUMNS if c in data}
    _sync_billing(platform_values, {**data, **(current.get("profile") or {})})
    if data.get("type") is not None:
        platform_values["organization_type"] = data["type"]
    with platform_session() as session:
        if platform_values:
            platform_values["updated_by"] = actor.user_id
            session.execute(
                text(
                    "UPDATE organization_profiles SET "
                    + ", ".join(f"{c} = :{c}" for c in platform_values)
                    + " WHERE organization_id = :id"
                ),
                {"id": org_id, **platform_values},
            )
        else:  # still advance the version: the LMS side changed
            session.execute(
                text(
                    "UPDATE organization_profiles SET updated_by = :a WHERE organization_id = :id"
                ),
                {"id": org_id, "a": actor.user_id},
            )
        _audit(
            session,
            actor,
            "organization.update",
            org_id,
            request_id=request_id,
            ip=ip,
            after={
                "status": _STATUS_OUT.get(current["status"], "ACTIVE"),
                "outcome": "updated",
                "count": int(admin_result["revoked"]) if admin_result else 0,  # admins revoked
                "delivered": bool(admin_result and admin_result.get("invited")),  # invited
            },
        )
        plan_change: dict[str, Any] | None = None
        if plan_id is not None:
            plan_change = entitlements.set_plan(session, org_id, plan_id, actor_id=actor.user_id)
            if plan_change["outcome"] != "unchanged":
                after = {
                    "plan_code": _plan_code(session, plan_id),
                    "outcome": plan_change["outcome"],
                }
                if plan_change["previous_plan"]:
                    after["previous_plan"] = plan_change["previous_plan"]
                _audit(
                    session,
                    actor,
                    "subscription.plan_changed",
                    org_id,
                    request_id=request_id,
                    ip=ip,
                    after=after,
                )
    pushed = (
        _push_entitlements(org_id)
        if plan_change is not None and plan_change["outcome"] != "unchanged"
        else None
    )
    emailed = False
    if admin_result is not None and admin_result.get("invited"):
        emailed = _send_invitation(admin_result, current["name"])
    result = get_organization(actor, org_id)
    if pushed is not None:
        result["entitlements_pushed"] = pushed
    if admin_result is not None:
        # What the admin step did, so the UI can say it exactly (never the token or an address).
        result["admin_change"] = {
            "created": bool(admin_result.get("created")),
            "revoked": int(admin_result.get("revoked", 0)),
            "invited": bool(admin_result.get("invited")),
            "email_queued": emailed,
        }
    return result


def _set_status(
    actor: PlatformActor,
    org_id: UUID,
    *,
    active: bool,
    reason: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    current = lms_client.get_organization(org_id)
    now_active = current["status"] == "active"
    if active and now_active:
        raise AppError(409, "ORGANIZATION_ALREADY_ACTIVE", "Organization is already active")
    if not active and current["status"] == "suspended":
        raise AppError(409, "ORGANIZATION_ALREADY_SUSPENDED", "Organization is already suspended")
    if active:
        lms_client.activate(org_id)
    else:
        lms_client.suspend(org_id)
    with platform_session() as session:
        _ensure_rows(session, org_id)
        _audit(
            session,
            actor,
            "organization.activate" if active else "organization.suspend",
            org_id,
            request_id=request_id,
            ip=ip,
            before={"status": _STATUS_OUT.get(current["status"], "ACTIVE")},
            after={"status": "ACTIVE" if active else "SUSPENDED"},
            reason=reason,
        )
    return get_organization(actor, org_id)


def suspend_organization(
    actor: PlatformActor,
    org_id: UUID,
    *,
    reason: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    return _set_status(actor, org_id, active=False, reason=reason, request_id=request_id, ip=ip)


def activate_organization(
    actor: PlatformActor,
    org_id: UUID,
    *,
    reason: str,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    return _set_status(actor, org_id, active=True, reason=reason, request_id=request_id, ip=ip)


def delete_organization(
    actor: PlatformActor,
    org_id: UUID,
    *,
    request_id: str | None = None,
    ip: str | None = None,
) -> dict[str, Any]:
    """Not supported: an organization owns an institution's records, so the console suspends it
    (which cuts every sign-in at once) instead of deleting it."""
    raise AppError(
        422,
        "DELETE_NOT_SUPPORTED",
        "An organization cannot be deleted. Suspend it instead; its data is kept.",
    )


# ------------------------------------------------------------------------------- CRM
def get_crm_profile(actor: PlatformActor, org_id: UUID) -> dict[str, Any]:
    lms_client.get_organization(org_id)  # must exist
    with platform_session() as session:
        _ensure_rows(session, org_id)
        row = session.execute(_CRM_ROW, {"id": org_id}).first()
    assert row is not None
    return dict(row._mapping)


def update_crm_profile(
    actor: PlatformActor,
    org_id: UUID,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    lms_client.get_organization(org_id)
    mgr_id = data.get("account_manager_id")
    with platform_session() as session:
        _ensure_rows(session, org_id)
        locked = session.execute(
            text("SELECT version FROM customer_profiles WHERE organization_id = :id FOR UPDATE"),
            {"id": org_id},
        ).first()
        assert locked is not None
        if locked.version != data["version"]:
            raise AppError(
                409,
                "VERSION_CONFLICT",
                "The resource was modified by another request",
                [{"field": "version", "current_version": locked.version}],
            )
        if "account_manager_id" in data:
            _validate_account_manager(session, mgr_id)
        session.execute(
            text(
                "UPDATE customer_profiles SET"
                " account_manager_id = CASE WHEN :set_mgr THEN :mgr_id ELSE account_manager_id END,"
                " lead_source = CASE WHEN :set_lead THEN :lead_source ELSE lead_source END,"
                " internal_notes = CASE WHEN :set_notes THEN :internal_notes ELSE internal_notes END"
                " WHERE organization_id = :id"
            ),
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


def deprovision_previous_org_admins(*_args: Any, **_kwargs: Any) -> list[UUID]:
    """Organization-scope invitations are not used here: the first administrator belongs to the
    institution app (the LMS). Kept only so `invitations/service.py` still imports."""
    raise AppError(
        422,
        "NOT_SUPPORTED",
        "Organization administrators are managed in the institution app",
    )


# ------------------------------------------------------------------------------ invitations
def list_invitations() -> list[dict[str, Any]]:
    """Every organization's administrator invitation (state, sent, expiry); never a token."""
    items = lms_client.list_invitations().get("items", [])
    return items if isinstance(items, list) else []


def resend_invitation(
    actor: PlatformActor, org_id: UUID, *, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    """A fresh single-use link for the administrator who has not accepted yet. The old link stops
    working; the e-mail goes out from here (a delivery failure is reported, never hidden)."""
    organization = lms_client.get_organization(org_id)
    invite = lms_client.admin_invitation(org_id)  # 409 ALREADY_ACTIVATED / 404 from the LMS
    emailed = _send_invitation(invite, organization["name"])
    with platform_session() as session:
        _audit(
            session,
            actor,
            "invitation.resent" if emailed else "invitation.delivery_failed",
            org_id,
            request_id=request_id,
            ip=ip,
            after={"delivered": emailed},
        )
    return {
        "email": invite["email"],
        "email_sent": emailed,
        "expires_at": invite["expires_at"],
    }


def revoke_invitation(
    actor: PlatformActor, org_id: UUID, user_id: UUID, *, request_id: str | None, ip: str | None
) -> dict[str, Any]:
    """End the open invitation now (the link stops working). The account is untouched."""
    result = lms_client.revoke_admin_invitation(org_id, user_id)
    with platform_session() as session:
        _audit(
            session,
            actor,
            "invitation.revoked",
            org_id,
            request_id=request_id,
            ip=ip,
            after={"revoked": int(result.get("revoked", 0))},
        )
    return {"revoked": int(result.get("revoked", 0))}

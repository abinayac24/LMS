# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Build an organization's entitlement snapshot and push it to the LMS.

The console owns the CATALOGUE (features, plans, limits, subscriptions); the LMS owns the ENFORCEMENT
and keeps its own copy (`tenant_entitlements`), exactly like the campus limit. This module is the
only place that turns a subscription into that copy.

Phase 1 pushes `mode = "report_only"` only: the LMS records what it WOULD block and blocks nothing.
An organization with no subscription has no snapshot, and the LMS treats that as unrestricted.
"""

import logging
import time
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core import deferred
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import lms_client

logger = logging.getLogger(__name__)

LEGACY_PLAN_CODE = "enterprise_legacy"

_SUBSCRIPTION = text(
    "SELECT s.organization_id, s.status, s.term_end, s.grace_seconds, s.plan_id, s.plan_version,"
    " p.code AS plan_code, p.name AS plan_name, p.export_when_restricted, s.enforcement_mode"
    " FROM subscriptions s JOIN plans p ON p.id = s.plan_id WHERE s.organization_id = :org"
)
_FEATURES = text(
    "SELECT f.key, COALESCE(pf.included, false) AS included,"
    " COALESCE(pf.staff_after_grace, 'view_only') AS staff,"
    " COALESCE(pf.student_after_grace, 'view_only') AS student"
    " FROM features f LEFT JOIN plan_features pf ON pf.feature_key = f.key AND pf.plan_id = :plan"
    " ORDER BY f.sort_order, f.key"
)
_LIMITS = text(
    "SELECT d.key, pl.value FROM limit_definitions d"
    " LEFT JOIN plan_limits pl ON pl.limit_key = d.key AND pl.plan_id = :plan ORDER BY d.sort_order"
)


def _apply_license(
    session: Session,
    org_id: UUID,
    sub: Any,
    features: dict[str, Any],
    limits: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None]:
    from app.platform_admin import licenses, lifecycle  # local: both import this module

    state = session.execute(
        text(
            f"SELECT {lifecycle.STATE_SQL} AS state FROM subscriptions s WHERE s.organization_id = :org"  # noqa: S608
        ),
        {"org": org_id, "default_grace": lifecycle.default_grace_seconds(session)},
    ).scalar_one()
    block = licenses.license_snapshot_block(session, org_id, state)
    if block is None:
        return features, limits, None
    overrides = licenses.live_overrides(session, org_id)
    eff_limits, eff_features, applied = licenses.apply_overrides(limits, features, overrides)
    block["overrides"] = applied
    return eff_features, eff_limits, block


def build_snapshot(session: Session, org_id: UUID) -> dict[str, Any] | None:
    """The snapshot for `org_id`, or None when it has no subscription."""
    sub = session.execute(_SUBSCRIPTION, {"org": org_id}).first()
    if sub is None:
        return None
    features = {
        row.key: {
            "included": bool(row.included),
            "staff": row.staff,
            "student": row.student,
        }
        for row in session.execute(_FEATURES, {"plan": sub.plan_id})
    }
    limits = {row.key: row.value for row in session.execute(_LIMITS, {"plan": sub.plan_id})}
    # A licensed organization: its live overrides are merged into the limits and features, so the LMS
    # enforces the EFFECTIVE values with no separate logic. No license = the plan as it is.
    features, limits, license_block = _apply_license(session, org_id, sub, features, limits)
    # The LMS gets the grace that APPLIES (the institution's own, else the platform default) so it
    # can work out the lifecycle state by itself, to the second.
    default_grace = session.execute(
        text("SELECT value_bigint FROM platform_settings WHERE key = 'default_grace_seconds'")
    ).scalar_one_or_none()
    effective_grace = (
        sub.grace_seconds
        if sub.grace_seconds is not None
        else (int(default_grace) if default_grace is not None else 7 * 24 * 3600)
    )
    return {
        "plan_code": sub.plan_code,
        "plan_name": sub.plan_name,
        "subscription_status": sub.status,
        "term_end": sub.term_end.isoformat() if sub.term_end else None,
        "grace_seconds": effective_grace,
        "export_when_restricted": bool(sub.export_when_restricted),
        "features": features,
        "limits": limits,
        # A License Key implies enforcement: limits, modules, expiry and suspension are always live.
        "mode": "enforce" if license_block is not None else sub.enforcement_mode,
        "license": license_block or {},
        # Monotonic: the LMS ignores a push that is older than what it already holds.
        "version": int(time.time() * 1000),
    }


def push_organization(org_id: UUID) -> bool:
    """Send the current snapshot to the LMS. False when the organization has no subscription."""
    with platform_session() as session:
        snapshot = build_snapshot(session, org_id)
    if snapshot is None:
        return False
    lms_client.put_entitlements(org_id, snapshot)
    return True


PUSH_ATTEMPTS = 4
PUSH_RETRY_SECONDS = (2.0, 5.0, 15.0)


def push_in_background(org_id: UUID) -> None:
    """Send the snapshot after the payer's confirmation instead of inside it (the LMS call was the
    slowest step, 22 s once). The snapshot is read fresh on every try, and the LMS ignores an older
    version, so retrying is safe. After the last failure the plan is still correct in the console and
    the next push (any plan change, Apply, or backfill) repairs the LMS copy."""

    def _job() -> None:
        for attempt in range(PUSH_ATTEMPTS):
            try:
                push_organization(org_id)
                return
            except AppError:
                logger.warning(
                    "background entitlement push failed (try %s of %s)", attempt + 1, PUSH_ATTEMPTS
                )
                if attempt < len(PUSH_RETRY_SECONDS):
                    time.sleep(PUSH_RETRY_SECONDS[attempt])

    deferred.run_later(_job)


def assign_plan(
    session: Session,
    org_id: UUID,
    plan_id: UUID,
    *,
    actor_id: UUID | None,
    source: str,
    license_reason: str = "first_plan_assigned",
    org_code: str | None = None,
) -> None:
    """Create the organization's subscription (or move it to `plan_id`) and record the term.

    Used by the legacy backfill and by Create organization. Callers that may also CHANGE a plan use
    `set_plan`.
    """
    plan = session.execute(
        text("SELECT version, term_seconds FROM plans WHERE id = :id"), {"id": plan_id}
    ).first()
    if plan is None:
        raise AppError(404, "PLAN_NOT_FOUND", "Plan not found")
    existing = session.execute(
        text("SELECT 1 FROM subscriptions WHERE organization_id = :org"),
        {"org": org_id},
    ).first()
    if existing is not None:
        raise AppError(409, "SUBSCRIPTION_EXISTS", "This organization already has a subscription")
    term_end_sql = "now() + make_interval(secs => :secs)" if plan.term_seconds else "NULL"
    session.execute(
        text(
            "INSERT INTO subscriptions (organization_id, plan_id, plan_version, term_start, term_end,"  # noqa: S608
            " created_by, updated_by)"
            f" VALUES (:org, :plan, :version, now(), {term_end_sql}, :actor, :actor)"
        ),
        {
            "org": org_id,
            "plan": plan_id,
            "version": plan.version,
            "secs": plan.term_seconds,
            "actor": actor_id,
        },
    )
    session.execute(
        text(
            "INSERT INTO subscription_terms (organization_id, plan_id, term_start, term_end, source,"
            " created_by) SELECT organization_id, plan_id, term_start, term_end, :source, :actor"
            " FROM subscriptions WHERE organization_id = :org"
        ),
        {"org": org_id, "source": source, "actor": actor_id},
    )
    # The FIRST plan is the only moment a License Key is issued (never for an organization without
    # a plan, and never again on a later plan change).
    from app.platform_admin import licenses  # local: licenses imports this module

    licenses.ensure_license(
        session,
        org_id,
        actor_id=actor_id,
        reason="backfill" if source == "legacy" else license_reason,
        org_code=org_code,
    )


def require_assignable_plan(session: Session, plan_id: UUID) -> Any:
    """The plan row, or an error when it does not exist or is archived (an archived plan can no
    longer be chosen for an institution)."""
    plan = session.execute(
        text("SELECT id, code, name, status FROM plans WHERE id = :id"), {"id": plan_id}
    ).first()
    if plan is None:
        raise AppError(
            422,
            "PLAN_NOT_FOUND",
            "That plan does not exist",
            [{"field": "plan_id", "message": "Unknown plan"}],
        )
    if plan.status != "active":
        raise AppError(
            422,
            "PLAN_ARCHIVED",
            "That plan is archived and cannot be chosen",
            [{"field": "plan_id", "message": "Archived plan"}],
        )
    return plan


def set_plan(
    session: Session,
    org_id: UUID,
    plan_id: UUID,
    *,
    actor_id: UUID | None,
    license_reason: str = "first_plan_assigned",
    org_code: str | None = None,
) -> dict[str, Any]:
    """Give the organization `plan_id`: create its subscription, or move it to another plan.

    A move starts a NEW term on the new plan from now (a Trial must not keep its 14-day end after
    becoming Starter), recorded in the ledger as `plan_change`. Choosing the plan it already has
    changes nothing. Returns what happened, for the audit record.
    """
    require_assignable_plan(session, plan_id)
    current = session.execute(
        text(
            "SELECT s.plan_id, p.code FROM subscriptions s JOIN plans p ON p.id = s.plan_id"
            " WHERE s.organization_id = :org FOR UPDATE OF s"
        ),
        {"org": org_id},
    ).first()
    if current is None:
        assign_plan(
            session,
            org_id,
            plan_id,
            actor_id=actor_id,
            source="initial",
            license_reason=license_reason,
            org_code=org_code,
        )
        return {"outcome": "assigned", "previous_plan": None}
    if current.plan_id == plan_id:
        return {"outcome": "unchanged", "previous_plan": current.code}

    plan = session.execute(
        text("SELECT version, term_seconds FROM plans WHERE id = :id"), {"id": plan_id}
    ).one()
    term_end_sql = "now() + make_interval(secs => :secs)" if plan.term_seconds else "NULL"
    session.execute(
        text(
            "UPDATE subscriptions SET plan_id = :plan, plan_version = :version, status = 'active',"  # noqa: S608
            " lifecycle_state = 'active', state_changed_at = now(),"
            f" term_start = now(), term_end = {term_end_sql}, updated_by = :actor,"
            " updated_at = now(), version = version + 1 WHERE organization_id = :org"
        ),
        {
            "org": org_id,
            "plan": plan_id,
            "version": plan.version,
            "secs": plan.term_seconds,
            "actor": actor_id,
        },
    )
    session.execute(
        text(
            "INSERT INTO subscription_terms (organization_id, plan_id, term_start, term_end, source,"
            " created_by) SELECT organization_id, plan_id, term_start, term_end, 'plan_change', :actor"
            " FROM subscriptions WHERE organization_id = :org"
        ),
        {"org": org_id, "actor": actor_id},
    )
    # Same License Key: only the plan (and so limits, modules and term) moved.
    from app.platform_admin import licenses  # local: licenses imports this module

    licenses.record_plan_change(
        session,
        org_id,
        outcome="changed",
        previous_plan=current.code,
        new_plan_id=plan_id,
        actor_id=actor_id,
    )
    return {"outcome": "changed", "previous_plan": current.code}


_SUMMARY_SQL = (
    "SELECT s.organization_id, s.plan_id, p.code AS plan_code, p.name AS plan_name, s.status,"
    " s.term_start, s.term_end, s.grace_seconds"
    " FROM subscriptions s JOIN plans p ON p.id = s.plan_id"
)


def subscription_summary(session: Session, org_id: UUID) -> dict[str, Any] | None:
    """The organization's plan in the shape the console shows, or None when it has none."""
    row = session.execute(
        text(_SUMMARY_SQL + " WHERE s.organization_id = :org"), {"org": org_id}
    ).first()
    return _summary_dict(row) if row is not None else None


def subscription_summaries(session: Session, org_ids: list[UUID]) -> dict[str, dict[str, Any]]:
    rows = session.execute(
        text(_SUMMARY_SQL + " WHERE s.organization_id = ANY(:ids)"), {"ids": org_ids}
    )
    return {str(r.organization_id): _summary_dict(r) for r in rows}


def _summary_dict(row: Any) -> dict[str, Any]:
    return {
        "plan_id": str(row.plan_id),
        "plan_code": row.plan_code,
        "plan_name": row.plan_name,
        "status": row.status,
        "term_start": row.term_start.isoformat() if row.term_start else None,
        "term_end": row.term_end.isoformat() if row.term_end else None,
        "grace_seconds": row.grace_seconds,
    }

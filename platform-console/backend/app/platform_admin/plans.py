# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Plans: the Super Admin's catalogue of what an institution may use.

A plan is data (see migration p0005): a name (editable for every plan, built-in ones too), a price,
an optional term, which features it includes, what happens to each feature AFTER the grace period
(for the institution staff and for students), and its limits.

Rules
* The plan `code` and the built-in flag never change; the name can.
* Editing a plan does NOT silently change institutions already on it: they keep the version they were
  given until "apply to subscribers" is run explicitly.
* A plan in use cannot be deleted (archive it: existing subscribers keep it, new ones cannot pick it).
* Core features cannot be removed from a plan.
* Every change is audited with before and after values (names, numbers and feature keys only).
"""

import re
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.writer import AuditEvent, write_audit_event
from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import entitlements
from app.platform_admin.actor import PlatformActor

AFTER_GRACE = ("full", "view_only", "hidden")
_CODE = re.compile(r"^[a-z][a-z0-9_]{1,40}$")

_PLAN_COLUMNS = (
    "p.id, p.code, p.name, p.description, p.status, p.is_builtin, p.price_minor, p.currency,"
    " p.term_seconds, p.export_when_restricted, p.visible_to_institutions, p.purchase_method, p.version, p.created_at, p.updated_at"
)


# --------------------------------------------------------------------------- reads
def list_features() -> list[dict[str, Any]]:
    with platform_session() as session:
        rows = session.execute(
            text(
                "SELECT key, name, description, portal, is_core, status FROM features"
                " ORDER BY sort_order, key"
            )
        )
        return [dict(r._mapping) for r in rows]


def list_limit_definitions() -> list[dict[str, Any]]:
    with platform_session() as session:
        rows = session.execute(
            text("SELECT key, name, unit FROM limit_definitions ORDER BY sort_order, key")
        )
        return [dict(r._mapping) for r in rows]


def list_plans(*, status: str | None) -> list[dict[str, Any]]:
    where = "WHERE p.status = :status" if status else ""
    with platform_session() as session:
        rows = session.execute(
            text(
                f"SELECT {_PLAN_COLUMNS},"  # noqa: S608 - fixed fragments, `status` is a bind parameter
                " (SELECT count(*) FROM subscriptions s WHERE s.plan_id = p.id) AS subscribers,"
                " (SELECT count(*) FROM plan_features pf WHERE pf.plan_id = p.id AND pf.included)"
                " AS feature_count"
                f" FROM plans p {where} ORDER BY p.is_builtin DESC, lower(p.name)"
            ),
            {"status": status} if status else {},
        )
        return [dict(r._mapping) for r in rows]


def _load_plan(session: Session, plan_id: UUID, *, lock: bool = False) -> dict[str, Any]:
    row = session.execute(
        text(
            f"SELECT {_PLAN_COLUMNS},"  # noqa: S608 - fixed fragments
            " (SELECT count(*) FROM subscriptions s WHERE s.plan_id = p.id) AS subscribers"
            f" FROM plans p WHERE p.id = :id {'FOR UPDATE' if lock else ''}"
        ),
        {"id": plan_id},
    ).first()
    if row is None:
        raise AppError(404, "PLAN_NOT_FOUND", "Plan not found")
    plan = dict(row._mapping)
    plan["features"] = [
        dict(r._mapping)
        for r in session.execute(
            text(
                "SELECT f.key, f.name, f.description, f.portal, f.is_core, f.status,"
                " COALESCE(pf.included, false) AS included,"
                " COALESCE(pf.staff_after_grace, 'view_only') AS staff_after_grace,"
                " COALESCE(pf.student_after_grace, 'view_only') AS student_after_grace"
                " FROM features f LEFT JOIN plan_features pf"
                " ON pf.feature_key = f.key AND pf.plan_id = :id ORDER BY f.sort_order, f.key"
            ),
            {"id": plan_id},
        )
    ]
    plan["limits"] = [
        dict(r._mapping)
        for r in session.execute(
            text(
                "SELECT d.key, d.name, d.unit, pl.value FROM limit_definitions d"
                " LEFT JOIN plan_limits pl ON pl.limit_key = d.key AND pl.plan_id = :id"
                " ORDER BY d.sort_order, d.key"
            ),
            {"id": plan_id},
        )
    ]
    return plan


def _load_plans(session: Session, plan_ids: list[UUID]) -> list[dict[str, Any]]:
    """Several plans in 3 queries (`_load_plan` costs 3 PER plan: a list of 6 plans was 18 round trips
    to a remote database). Same shape as `_load_plan`; plans that do not exist are left out."""
    if not plan_ids:
        return []
    rows = session.execute(
        text(
            f"SELECT {_PLAN_COLUMNS},"  # noqa: S608 - fixed fragments
            " (SELECT count(*) FROM subscriptions s WHERE s.plan_id = p.id) AS subscribers"
            " FROM plans p WHERE p.id = ANY(:ids)"
        ),
        {"ids": plan_ids},
    ).all()
    by_id: dict[Any, dict[str, Any]] = {}
    for row in rows:
        plan = dict(row._mapping)
        plan["features"] = []
        plan["limits"] = []
        by_id[plan["id"]] = plan
    for r in session.execute(
        text(
            "SELECT pid.id AS plan_id, f.key, f.name, f.description, f.portal, f.is_core, f.status,"
            " COALESCE(pf.included, false) AS included,"
            " COALESCE(pf.staff_after_grace, 'view_only') AS staff_after_grace,"
            " COALESCE(pf.student_after_grace, 'view_only') AS student_after_grace"
            " FROM unnest(CAST(:ids AS uuid[])) AS pid(id) CROSS JOIN features f"
            " LEFT JOIN plan_features pf ON pf.feature_key = f.key AND pf.plan_id = pid.id"
            " ORDER BY f.sort_order, f.key"
        ),
        {"ids": plan_ids},
    ):
        item = dict(r._mapping)
        by_id[item.pop("plan_id")]["features"].append(item)
    for r in session.execute(
        text(
            "SELECT pid.id AS plan_id, d.key, d.name, d.unit, pl.value"
            " FROM unnest(CAST(:ids AS uuid[])) AS pid(id) CROSS JOIN limit_definitions d"
            " LEFT JOIN plan_limits pl ON pl.limit_key = d.key AND pl.plan_id = pid.id"
            " ORDER BY d.sort_order, d.key"
        ),
        {"ids": plan_ids},
    ):
        item = dict(r._mapping)
        by_id[item.pop("plan_id")]["limits"].append(item)
    return [by_id[i] for i in plan_ids if i in by_id]


def get_plan(plan_id: UUID) -> dict[str, Any]:
    with platform_session() as session:
        return _load_plan(session, plan_id)


# --------------------------------------------------------------------------- audit
def _summary(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "plan_code": plan["code"],
        "plan_name": plan["name"],
        "status": plan["status"],
        "price_minor": int(plan["price_minor"]),
        "currency": plan["currency"],
        "term_seconds": plan["term_seconds"],
        "export_when_restricted": bool(plan["export_when_restricted"]),
        "visible_to_institutions": bool(plan["visible_to_institutions"]),
        "purchase_method": plan["purchase_method"],
        "feature_count": sum(1 for f in plan["features"] if f["included"]),
        "version": int(plan["version"]),
    }


def _diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    old = {f["key"]: f for f in before["features"]}
    new = {f["key"]: f for f in after["features"]}
    added = sorted(k for k in new if new[k]["included"] and not old[k]["included"])
    removed = sorted(k for k in new if old[k]["included"] and not new[k]["included"])
    changed = sorted(
        k
        for k in new
        if new[k]["included"]
        and old[k]["included"]
        and (
            new[k]["staff_after_grace"] != old[k]["staff_after_grace"]
            or new[k]["student_after_grace"] != old[k]["student_after_grace"]
        )
    )
    old_limits = {limit["key"]: limit["value"] for limit in before["limits"]}
    limits = sorted(
        limit["key"] for limit in after["limits"] if old_limits.get(limit["key"]) != limit["value"]
    )
    out: dict[str, Any] = {}
    if added:
        out["features_added"] = ",".join(added)
    if removed:
        out["features_removed"] = ",".join(removed)
    if changed:
        out["features_changed"] = ",".join(changed)
    if limits:
        out["limits_changed"] = ",".join(limits)
    return out


def _audit(
    session: Session,
    actor: PlatformActor,
    action: str,
    plan_id: UUID,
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
            resource_type="plan",
            resource_id=plan_id,
            actor_user_id=actor.user_id,
            request_id=request_id,
            ip_address=ip,
            before_values=before,
            after_values=after,
            reason=reason,
        ),
    )


# --------------------------------------------------------------------------- validation + writes
def _validate_content(session: Session, data: dict[str, Any]) -> None:
    catalogue = {
        r.key: r.is_core for r in session.execute(text("SELECT key, is_core FROM features"))
    }
    limit_keys = {r.key for r in session.execute(text("SELECT key FROM limit_definitions"))}
    seen: set[str] = set()
    for item in data["features"]:
        key = item["key"]
        if key not in catalogue:
            raise AppError(422, "UNKNOWN_FEATURE", f"Unknown feature '{key}'")
        if key in seen:
            raise AppError(422, "DUPLICATE_FEATURE", f"Feature '{key}' is listed twice")
        seen.add(key)
        for side in ("staff_after_grace", "student_after_grace"):
            if item[side] not in AFTER_GRACE:
                raise AppError(422, "INVALID_AFTER_GRACE", f"{side} must be one of {AFTER_GRACE}")
        if catalogue[key] and not item["included"]:
            raise AppError(
                422,
                "CORE_FEATURE_REQUIRED",
                f"'{key}' is a core feature and cannot be removed",
            )
    for key, value in data["limits"].items():
        if key not in limit_keys:
            raise AppError(422, "UNKNOWN_LIMIT", f"Unknown limit '{key}'")
        if value is not None and value < 0:
            raise AppError(422, "INVALID_LIMIT", f"Limit '{key}' cannot be negative")


def _write_content(session: Session, plan_id: UUID, data: dict[str, Any]) -> None:
    given = {item["key"]: item for item in data["features"]}
    for row in session.execute(text("SELECT key, is_core FROM features")):
        item = given.get(row.key) or {
            "included": bool(row.is_core),
            "staff_after_grace": "view_only",
            "student_after_grace": "view_only",
        }
        session.execute(
            text(
                "INSERT INTO plan_features (plan_id, feature_key, included, staff_after_grace,"
                " student_after_grace) VALUES (:p, :k, :i, :s, :t)"
                " ON CONFLICT (plan_id, feature_key) DO UPDATE SET included = EXCLUDED.included,"
                " staff_after_grace = EXCLUDED.staff_after_grace,"
                " student_after_grace = EXCLUDED.student_after_grace"
            ),
            {
                "p": plan_id,
                "k": row.key,
                "i": bool(item["included"]) or bool(row.is_core),
                "s": item["staff_after_grace"],
                "t": item["student_after_grace"],
            },
        )
    for row in session.execute(text("SELECT key FROM limit_definitions")):
        session.execute(
            text(
                "INSERT INTO plan_limits (plan_id, limit_key, value) VALUES (:p, :k, :v)"
                " ON CONFLICT (plan_id, limit_key) DO UPDATE SET value = EXCLUDED.value"
            ),
            {"p": plan_id, "k": row.key, "v": data["limits"].get(row.key)},
        )


def _conflict(exc: IntegrityError) -> AppError:
    message = str(exc.orig)
    if "ux_plans_name" in message:
        return AppError(409, "PLAN_NAME_EXISTS", "Another plan already has this name")
    if "ux_plans_code" in message:
        return AppError(409, "PLAN_CODE_EXISTS", "Another plan already has this code")
    return AppError(409, "PLAN_CONFLICT", "The plan could not be saved")


def create_plan(
    actor: PlatformActor,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    if not _CODE.fullmatch(data["code"]):
        raise AppError(
            422,
            "INVALID_PLAN_CODE",
            "Plan code must be 2-41 characters: lowercase letters, digits, underscore",
            [{"field": "code", "message": "Pattern mismatch"}],
        )
    with platform_session() as session:
        _validate_content(session, data)
        try:
            plan_id = session.execute(
                text(
                    "INSERT INTO plans (code, name, description, price_minor, currency, term_seconds,"
                    " export_when_restricted, visible_to_institutions, purchase_method, created_by, updated_by)"
                    " VALUES (:code, :name, :description, :price, :currency, :term, :export, :visible, COALESCE(:method, 'approval'), :a, :a)"
                    " RETURNING id"
                ),
                {
                    "code": data["code"],
                    "name": data["name"],
                    "description": data["description"],
                    "price": data["price_minor"],
                    "currency": data["currency"],
                    "term": data["term_seconds"],
                    "export": data["export_when_restricted"],
                    "visible": data["visible_to_institutions"],
                    "method": data.get("purchase_method"),
                    "a": actor.user_id,
                },
            ).scalar_one()
        except IntegrityError as exc:
            raise _conflict(exc) from None
        _write_content(session, plan_id, data)
        plan = _load_plan(session, plan_id)
        _audit(
            session,
            actor,
            "plan.created",
            plan_id,
            request_id=request_id,
            ip=ip,
            after={**_summary(plan), **_diff(_empty(plan), plan)},
        )
        return plan


def _empty(plan: dict[str, Any]) -> dict[str, Any]:
    """A baseline with the same keys but nothing included, so a new plan's diff lists everything."""
    return {
        "features": [
            {
                **f,
                "included": False,
                "staff_after_grace": "view_only",
                "student_after_grace": "view_only",
            }
            for f in plan["features"]
        ],
        "limits": [{**limit, "value": None} for limit in plan["limits"]],
    }


def update_plan(
    actor: PlatformActor,
    plan_id: UUID,
    *,
    data: dict[str, Any],
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    with platform_session() as session:
        before = _load_plan(session, plan_id, lock=True)
        if before["version"] != data["version"]:
            raise AppError(
                409,
                "VERSION_CONFLICT",
                "The plan was modified by another request. Reload and try again.",
                [{"field": "version", "current_version": before["version"]}],
            )
        _validate_content(session, data)
        try:
            session.execute(
                text(
                    "UPDATE plans SET name = :name, description = :description,"
                    " price_minor = :price, currency = :currency, term_seconds = :term,"
                    " export_when_restricted = :export, visible_to_institutions = :visible,"
                    " purchase_method = COALESCE(:method, purchase_method), updated_by = :a WHERE id = :id"
                ),
                {
                    "id": plan_id,
                    "name": data["name"],
                    "description": data["description"],
                    "price": data["price_minor"],
                    "currency": data["currency"],
                    "term": data["term_seconds"],
                    "export": data["export_when_restricted"],
                    "visible": data["visible_to_institutions"],
                    "method": data.get("purchase_method"),
                    "a": actor.user_id,
                },
            )
        except IntegrityError as exc:
            raise _conflict(exc) from None
        _write_content(session, plan_id, data)
        after = _load_plan(session, plan_id)
        _audit(
            session,
            actor,
            "plan.updated",
            plan_id,
            request_id=request_id,
            ip=ip,
            before=_summary(before),
            after={**_summary(after), **_diff(before, after)},
        )
        return after


def set_archived(
    actor: PlatformActor,
    plan_id: UUID,
    *,
    archived: bool,
    request_id: str | None,
    ip: str | None,
) -> dict[str, Any]:
    with platform_session() as session:
        before = _load_plan(session, plan_id, lock=True)
        target = "archived" if archived else "active"
        if before["status"] == target:
            raise AppError(409, "PLAN_STATUS_UNCHANGED", f"The plan is already {target}")
        session.execute(
            text("UPDATE plans SET status = :s, updated_by = :a WHERE id = :id"),
            {"id": plan_id, "s": target, "a": actor.user_id},
        )
        after = _load_plan(session, plan_id)
        _audit(
            session,
            actor,
            "plan.archived" if archived else "plan.restored",
            plan_id,
            request_id=request_id,
            ip=ip,
            before={"status": before["status"], "plan_code": before["code"]},
            after={"status": target, "plan_code": after["code"]},
        )
        return after


def delete_plan(
    actor: PlatformActor, plan_id: UUID, *, request_id: str | None, ip: str | None
) -> None:
    with platform_session() as session:
        plan = _load_plan(session, plan_id, lock=True)
        if plan["subscribers"]:
            raise AppError(
                409,
                "PLAN_IN_USE",
                f"{plan['subscribers']} institution(s) are on this plan. Archive it instead.",
                [{"field": "subscribers", "count": int(plan["subscribers"])}],
            )
        session.execute(text("DELETE FROM plans WHERE id = :id"), {"id": plan_id})
        _audit(
            session,
            actor,
            "plan.deleted",
            plan_id,
            request_id=request_id,
            ip=ip,
            before=_summary(plan),
        )


def apply_to_subscribers(
    actor: PlatformActor, plan_id: UUID, *, request_id: str | None, ip: str | None
) -> dict[str, int]:
    """Give every institution on this plan the plan's CURRENT version and push it to the LMS."""
    with platform_session() as session:
        plan = _load_plan(session, plan_id, lock=True)
        orgs = [
            r.organization_id
            for r in session.execute(
                text("SELECT organization_id FROM subscriptions WHERE plan_id = :id"),
                {"id": plan_id},
            )
        ]
        session.execute(
            text("UPDATE subscriptions SET plan_version = :v, updated_by = :a WHERE plan_id = :id"),
            {"id": plan_id, "v": plan["version"], "a": actor.user_id},
        )
    pushed = failed = 0
    for org_id in orgs:
        try:
            entitlements.push_organization(org_id)
            pushed += 1
        except AppError:
            failed += 1
    with platform_session() as session:
        _audit(
            session,
            actor,
            "plan.applied",
            plan_id,
            request_id=request_id,
            ip=ip,
            after={
                "plan_code": plan["code"],
                "version": int(plan["version"]),
                "count": pushed,
                "outcome": "partial" if failed else "applied",
            },
        )
    return {"pushed": pushed, "failed": failed}

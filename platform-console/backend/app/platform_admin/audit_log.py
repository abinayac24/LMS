# ruff: noqa: E501  (long SQL strings and docstring lines)
"""Audit Management: read the console's audit trail (who did what, when, to which record).

Read-only. The rows are written by the module that performs the action (organizations, plans, roles,
sign-in ...) in the same transaction as the change, and `audit_events` is append-only in the database.
The actor's display name comes from the platform account (the audit values themselves never carry a
name or an e-mail address, ADR-0021). The client address is never returned.
"""

import csv
import io
import json
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.audit.writer import AuditEvent, write_audit_event
from app.core.pagination import PageParams, SortSpec
from app.database.platform import platform_session

AUDIT_SORTABLE: dict[str, str] = {"occurred_at": "a.occurred_at", "action": "a.action"}


def _where(
    *,
    action: str | None,
    resource_type: str | None,
    actor_user_id: UUID | None,
    organization_id: UUID | None,
    resource_id: UUID | None,
    occurred_from: datetime | None,
    occurred_to: datetime | None,
) -> tuple[str, dict[str, Any]]:
    """The WHERE clause shared by the list and the export (fixed fragments, bind parameters only)."""
    conditions = ["true"]
    params: dict[str, Any] = {}
    for column, name, value in (
        ("a.action", "action", action),
        ("a.resource_type", "resource_type", resource_type),
        ("a.actor_user_id", "actor_user_id", actor_user_id),
        ("a.organization_id", "organization_id", organization_id),
        ("a.resource_id", "resource_id", resource_id),
    ):
        if value is not None:
            conditions.append(f"{column} = :{name}")
            params[name] = value
    if occurred_from is not None:
        conditions.append("a.occurred_at >= :occurred_from")
        params["occurred_from"] = occurred_from
    if occurred_to is not None:
        conditions.append("a.occurred_at <= :occurred_to")
        params["occurred_to"] = occurred_to
    return " AND ".join(conditions), params


def list_audit_events(
    page: PageParams,
    sort: SortSpec,
    *,
    action: str | None,
    resource_type: str | None,
    actor_user_id: UUID | None,
    organization_id: UUID | None,
    resource_id: UUID | None,
    occurred_from: datetime | None,
    occurred_to: datetime | None,
) -> tuple[list[dict[str, Any]], int]:
    where, params = _where(
        action=action,
        resource_type=resource_type,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        resource_id=resource_id,
        occurred_from=occurred_from,
        occurred_to=occurred_to,
    )
    params.update({"limit": page.page_size, "offset": page.offset})
    order = f"{AUDIT_SORTABLE[sort.field]} {'ASC' if sort.order == 'asc' else 'DESC'}"
    # S608: fixed fragments and an allow-listed ORDER BY; every value is a bind parameter.
    listing = text(
        "SELECT a.id, a.occurred_at, a.action, a.resource_type, a.resource_id, a.organization_id,"  # noqa: S608
        " a.actor_user_id, u.full_name AS actor_name, a.reason, a.before_values, a.after_values,"
        " a.request_id FROM audit_events a LEFT JOIN users u"
        " ON u.id = a.actor_user_id AND u.account_type = 'PLATFORM'"
        f" WHERE {where} ORDER BY {order}, a.id LIMIT :limit OFFSET :offset"
    )
    counting = text(f"SELECT count(*) FROM audit_events a WHERE {where}")  # noqa: S608
    with platform_session() as session:
        rows = [dict(r._mapping) for r in session.execute(listing, params)]
        total = int(session.execute(counting, params).scalar_one())
    return rows, total


def list_actions() -> list[str]:
    """Every action name that has been recorded (for the filter drop-down)."""
    with platform_session() as session:
        return [
            r.action
            for r in session.execute(
                text("SELECT DISTINCT action FROM audit_events ORDER BY action")
            )
        ]


def list_resource_types() -> list[str]:
    """Every record type that has been recorded (for the filter drop-down)."""
    with platform_session() as session:
        return [
            r.resource_type
            for r in session.execute(
                text("SELECT DISTINCT resource_type FROM audit_events ORDER BY resource_type")
            )
        ]


EXPORT_LIMIT = 10_000


def export_audit_events(
    *,
    action: str | None,
    resource_type: str | None,
    actor_user_id: UUID | None,
    organization_id: UUID | None,
    resource_id: UUID | None,
    occurred_from: datetime | None,
    occurred_to: datetime | None,
) -> tuple[list[dict[str, Any]], bool]:
    """Up to EXPORT_LIMIT newest matching rows, and whether more matched (the file is then partial)."""
    where, params = _where(
        action=action,
        resource_type=resource_type,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        resource_id=resource_id,
        occurred_from=occurred_from,
        occurred_to=occurred_to,
    )
    params["limit"] = EXPORT_LIMIT + 1
    query = text(
        "SELECT a.occurred_at, a.action, a.resource_type, a.resource_id, a.organization_id,"  # noqa: S608
        " u.full_name AS actor_name, a.reason, a.before_values, a.after_values, a.request_id"
        " FROM audit_events a LEFT JOIN users u"
        " ON u.id = a.actor_user_id AND u.account_type = 'PLATFORM'"
        f" WHERE {where} ORDER BY a.occurred_at DESC, a.id LIMIT :limit"
    )
    with platform_session() as session:
        rows = [dict(r._mapping) for r in session.execute(query, params)]
    return rows[:EXPORT_LIMIT], len(rows) > EXPORT_LIMIT


_CSV_HEADER = (
    "when", "action", "record_type", "record_id", "institution_id",
    "done_by", "reason", "before", "after", "request_id",
)  # fmt: skip


FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value: Any) -> str:
    """One CSV cell. A leading = + - @ (or tab / CR) would run as a formula in a spreadsheet, so it is
    prefixed with an apostrophe."""
    text_value = "" if value is None else str(value)
    return "'" + text_value if text_value[:1] in FORMULA_STARTS else text_value


def to_csv(rows: list[dict[str, Any]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(_CSV_HEADER)
    for r in rows:
        writer.writerow(
            _safe_cell(v)
            for v in (
                r["occurred_at"].isoformat(),
                r["action"],
                r["resource_type"],
                r["resource_id"],
                r["organization_id"],
                r["actor_name"],
                r["reason"],
                json.dumps(r["before_values"], sort_keys=True) if r["before_values"] else "",
                json.dumps(r["after_values"], sort_keys=True) if r["after_values"] else "",
                r["request_id"],
            )
        )
    return out.getvalue()


def record_export(actor_user_id: UUID, count: int) -> None:
    """Exporting the trail is itself recorded (who, when, how many rows; never the filters' values)."""
    with platform_session() as session:
        write_audit_event(
            session,
            AuditEvent(
                action="audit.exported", resource_type="audit_events", resource_id=None,
                organization_id=None, actor_user_id=actor_user_id, after_values={"count": count},
            ),
        )  # fmt: skip

"""CSV export shared by the institution lists and the People lists.

Callers are responsible for the permission checks (``data.export`` AND the list's read permission)
and for building the SAME statement the list uses (so filters, tenant RLS and the caller's scope
apply identically). This module only caps, serialises and audits.
"""

import csv
import io
from collections.abc import Callable, Iterable
from typing import Any

from fastapi import Response
from sqlalchemy import Select

from app.authz.context import AuthContext
from app.modules.crud.toolkit import ListParams, audit

MAX_EXPORT_ROWS = 5000
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
# Never exported: one-time secrets and transport flags that exist only on create responses.
SECRET_FIELDS = frozenset({"temporary_password", "email_sent"})


def csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    text = value.isoformat() if hasattr(value, "isoformat") else str(value)
    # A cell starting with = + - @ would run as a formula when opened in a spreadsheet.
    return "'" + text if text.startswith(_FORMULA_PREFIXES) else text


def rows_to_csv(
    schema: Any,
    items: list[Any],
    *,
    exclude: Iterable[str] = (),
    render: dict[str, Callable[[Any], Any]] | None = None,
) -> str:
    """CSV with the response schema's (camelCase) fields as columns; UTF-8 BOM for Excel.

    ``render`` turns a field into a flat value (e.g. a list into text) before escaping."""
    skip = SECRET_FIELDS | set(exclude)
    fields = [
        (name, info.alias or name) for name, info in schema.model_fields.items() if name not in skip
    ]
    render = render or {}
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow([alias for _, alias in fields])
    for item in items:
        writer.writerow(
            [
                csv_cell(
                    render[name](getattr(item, name)) if name in render else getattr(item, name)
                )
                for name, _ in fields
            ]
        )
    return "﻿" + buffer.getvalue()


async def export_csv(
    ctx: AuthContext,
    stmt: Select[Any] | None,
    *,
    schema: Any,
    to_out: Callable[[Any], Any],
    audit_action: str,
    entity: str,
    filename: str,
    params: ListParams,
    exclude: Iterable[str] = (),
    render: dict[str, Callable[[Any], Any]] | None = None,
    finalize: Callable[[AuthContext, list[Any]], Any] | None = None,
) -> Response:
    """Runs ``stmt`` (None = the caller may see nothing), caps it at ``MAX_EXPORT_ROWS``, writes
    the audit row and returns the CSV. ``finalize`` (async) may enrich the built items."""
    rows: list[Any] = []
    if stmt is not None:
        rows = list((await ctx.db.execute(stmt.limit(MAX_EXPORT_ROWS + 1))).all())
    truncated = len(rows) > MAX_EXPORT_ROWS
    rows = rows[:MAX_EXPORT_ROWS]
    items = [to_out(r) for r in rows]
    if finalize is not None:
        await finalize(ctx, items)
    content = rows_to_csv(schema, items, exclude=exclude, render=render)
    await audit(
        ctx,
        audit_action,
        entity,
        None,
        {"rows": len(items), "truncated": truncated, "filters": dict(params.raw)},
    )
    await ctx.db.commit()
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    if truncated:
        headers["X-Export-Truncated"] = "true"
    return Response(content, media_type="text/csv; charset=utf-8", headers=headers)

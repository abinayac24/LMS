"""Spec-driven CRUD router for the institution resources.

One builder produces list / create / get / update / activate / deactivate for every resource,
so authorization, tenant safety, validation and auditing are applied *uniformly*:

* RBAC       - ``require_permission`` on every route (per-action keys via ``Spec.perms``).
* ABAC       - hierarchical resources (campus..section) are filtered in SQL for lists
               (``scope_clause``) and checked per item/parent (``ctx.authz.authorize``).
               Tenant-level reference data (academic years, semesters, calendar) is readable
               with the read permission, writable only by tenant-wide holders.
* Tenant     - the tenant id is never accepted from clients; rows are stamped from the
               authenticated context and RLS + composite FKs enforce the rest.
* Lifecycle  - no hard deletes: ``deactivate`` / ``activate`` with child/parent guards.
* Concurrency - models with ``version`` reject a PATCH carrying a stale ``version`` (409).
* Audit      - every mutation writes an audit event; actor columns are stamped when present.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import Select, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.authz.types import ResourceRef
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.entitlements import limits
from app.modules.crud import idempotency as idem
from app.modules.crud.export import export_csv
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import (
    ListParams,
    apply_search,
    apply_sort,
    audit,
    diff,
    integrity_to_conflict,
    list_params,
    paginate,
)
from app.modules.institution.impact import Impact, blockers_message, deny, payload
from app.modules.institution.scoping import scope_clause

Hook = Callable[[AsyncSession, dict[str, Any], Any], Awaitable[None]]
CtxHook = Callable[[AuthContext, dict[str, Any], Any], Awaitable[None]]
Guard = Callable[[AsyncSession, uuid.UUID], Awaitable[str | None]]
Dependents = Callable[[AsyncSession, uuid.UUID], Awaitable[list[Impact]]]


@dataclass
class ParentSpec:
    field: str  # attribute on the child holding the parent id, e.g. "campus_id"
    model: Any
    kind: str | None  # hierarchy kind of the parent (None = tenant-level reference)
    label: str  # human name for errors
    allowed_statuses: tuple[str, ...] = ("active",)  # parent states that accept new children


@dataclass
class Spec:
    name: str
    plural: str
    model: Any
    kind: str | None
    read_perm: str
    manage_perm: str
    create_schema: Any
    update_schema: Any
    out_schema: Any
    base_select: Callable[[], Select[Any]]
    sortable: dict[str, Any]
    search: list[Any]
    filters: dict[str, Any] = field(default_factory=dict)  # query-param -> column
    messages: dict[str, str] = field(default_factory=dict)
    parent: ParentSpec | None = None
    extra_parents: list[ParentSpec] = field(default_factory=list)  # existence-checked only
    deactivate_guard: Guard | None = None
    validate: Hook | None = None
    extra_filter: Callable[[Select[Any], ListParams], Select[Any]] | None = None
    default_sort: str = "name"
    immutable_after_create: tuple[str, ...] = ()
    # Per-action permission overrides: create / update / activate / deactivate (and read).
    # Anything not listed falls back to read_perm / manage_perm.
    perms: dict[str, str] = field(default_factory=dict)
    # Runs before create: fills server-side values (e.g. institution_id) using the context.
    prepare_create: CtxHook | None = None
    # Extra validation that needs the caller (e.g. authorize a new parent); create + update.
    validate_ctx: CtxHook | None = None
    # Counts of records that depend on an item (shown before deactivating).
    dependents: Dependents | None = None
    # Runs in the same transaction right after an item is deactivated.
    after_deactivate: Callable[[AsyncSession, Any], Awaitable[None]] | None = None
    # Runs in the delete's transaction before the row is removed: deletes rows the record OWNS
    # (never other records' data), e.g. a program's campus-availability rows.
    before_delete: Callable[[AsyncSession, Any], Awaitable[None]] | None = None
    # Request-only fields (not columns): popped before the row is written, handed to the hooks
    # as ``values["_extras"]`` and to ``after_create``.
    transient: tuple[str, ...] = ()
    after_create: (
        Callable[[AuthContext, uuid.UUID, dict[str, Any], dict[str, Any]], Awaitable[None]] | None
    ) = None
    # Statuses accepted by the list filter; ``lifecycle`` resources move between them through
    # dedicated transition endpoints instead of the generic activate/deactivate pair.
    statuses: tuple[str, ...] = ("active", "inactive")
    lifecycle: bool = False
    # Narrows what the *caller* may read (e.g. calendar audience); applied to lists and to
    # get-by-id, where a hidden record is reported as not found.
    read_filter: Callable[[AuthContext, Select[Any]], Select[Any]] | None = None

    def perm(self, action: str) -> str:
        return self.perms.get(action) or (self.read_perm if action == "read" else self.manage_perm)


def _model_dict(obj: Any) -> dict[str, Any]:
    return {a.key: getattr(obj, a.key) for a in inspect(type(obj)).mapper.column_attrs}


def row_to_out(spec: Spec, row: Any) -> Any:
    data = _model_dict(row[0])
    data.update({k: v for k, v in row._mapping.items() if isinstance(k, str)})  # extra labels
    return spec.out_schema.model_validate(data)


async def fetch_row(ctx: AuthContext, spec: Spec, item_id: uuid.UUID) -> Any:
    row = (await ctx.db.execute(spec.base_select().where(spec.model.id == item_id))).first()  # type: ignore[attr-defined]
    if row is None:
        raise NotFoundError(f"{spec.name.capitalize()} not found")
    return row


async def require_unrestricted(ctx: AuthContext, permission: str) -> None:
    if not (await ctx.authz.scope_filter(permission)).unrestricted:
        raise ForbiddenError("This action requires institution-wide access")


async def authorize_item(ctx: AuthContext, spec: Spec, permission: str, item_id: uuid.UUID) -> None:
    if spec.kind is not None:
        await ctx.authz.authorize(permission, ResourceRef(spec.kind, item_id))
    elif permission != spec.perm("read"):
        await require_unrestricted(ctx, permission)


async def _check_parents(
    ctx: AuthContext, spec: Spec, values: dict[str, Any], permission: str
) -> None:
    """Existence + authorization of the parent(s) a new row is attached to."""
    for parent in ([spec.parent] if spec.parent else []) + spec.extra_parents:
        parent_id = values.get(parent.field)
        if parent_id is None:
            continue
        found = await ctx.db.get(parent.model, parent_id, with_for_update={"read": True})
        if found is None:
            raise ValidationFailedError(
                f"Unknown {parent.label}",
                details=[{"field": parent.field, "message": f"{parent.label} not found"}],
            )
        if getattr(found, "status", "active") not in parent.allowed_statuses:
            raise ConflictError(f"The selected {parent.label} is {getattr(found, 'status', '')}")
    if spec.parent is not None and spec.kind is not None and spec.parent.kind is not None:
        await ctx.authz.authorize(
            permission, ResourceRef(spec.parent.kind, values[spec.parent.field])
        )
    else:
        await require_unrestricted(ctx, permission)


def build_router(spec: Spec) -> APIRouter:
    router = APIRouter(prefix=f"/{spec.plural}", tags=[spec.plural])
    out = spec.out_schema
    create_schema: Any = spec.create_schema
    update_schema: Any = spec.update_schema
    read = Depends(require_permission(spec.perm("read")))
    create_dep = Depends(require_permission(spec.perm("create")))
    update_dep = Depends(require_permission(spec.perm("update")))
    activate_dep = Depends(require_permission(spec.perm("activate")))
    deactivate_dep = Depends(require_permission(spec.perm("deactivate")))
    has_actor = hasattr(spec.model, "updated_by")
    actor = f"institution.{spec.name}"

    async def list_statement(ctx: AuthContext, params: ListParams) -> Select[Any] | None:
        """The filtered, sorted list query for the caller (None = they may see nothing)."""
        stmt = spec.base_select()
        if spec.read_filter is not None:
            stmt = spec.read_filter(ctx, stmt)
        if spec.kind is not None:
            flt = await ctx.authz.scope_filter(spec.perm("read"))
            if flt.is_empty:
                return None
            stmt = stmt.where(scope_clause(spec.kind, spec.model.id, flt))  # type: ignore[attr-defined]
        if params.status:
            if params.status not in spec.statuses:
                raise ValidationFailedError(
                    "Invalid status",
                    details=[{"field": "status", "message": " or ".join(spec.statuses)}],
                )
            stmt = stmt.where(spec.model.status == params.status)  # type: ignore[attr-defined]
        for param, column in spec.filters.items():
            raw = params.raw.get(param)
            if raw:
                value: Any = params.uuid_filter(param) if param.endswith("Id") else raw
                if param == "isPrimary":
                    value = raw.lower() in ("1", "true", "yes")
                stmt = stmt.where(column == value)
        if spec.extra_filter:
            stmt = spec.extra_filter(stmt, params)
        stmt = apply_search(stmt, params.q, spec.search)
        return apply_sort(stmt, params.sort, spec.sortable, spec.default_sort)

    @router.get("", response_model=Envelope[list[out]], summary=f"List {spec.plural}")  # type: ignore[valid-type]
    async def list_items(
        request: Request, ctx: AuthContext = read, params: ListParams = Depends(list_params)
    ) -> dict[str, Any]:
        stmt = await list_statement(ctx, params)
        if stmt is None:
            return ok([], {"total": 0, "page": params.page, "pageSize": params.page_size})
        rows, meta = await paginate(ctx.db, stmt, params)
        return ok([row_to_out(spec, r) for r in rows], meta)

    # Registered before "/{item_id}" so "export" is never read as an id.
    @router.get(
        "/export",
        summary=f"Export {spec.plural} as CSV",
        response_class=Response,
        dependencies=[Depends(write_rate_limit)],
    )
    async def export_items(
        ctx: AuthContext = Depends(require_permission(P.EXPORT_DATA)),
        params: ListParams = Depends(list_params),
    ) -> Response:
        """Same filters, scope and sort as the list, as CSV (at most ``MAX_EXPORT_ROWS`` rows).

        Exporting needs ``data.export`` *and* the list's own read permission, so it can never
        reveal more than the screen already shows the caller."""
        await ctx.authz.require(spec.perm("read"))
        return await export_csv(
            ctx,
            await list_statement(ctx, params),
            schema=out,
            to_out=lambda r: row_to_out(spec, r),
            audit_action=f"institution.{spec.name}.exported",
            entity=spec.name,
            filename=f"{spec.plural}.csv",
            params=params,
        )

    @router.post(
        "",
        status_code=201,
        response_model=Envelope[out],
        summary=f"Create {spec.name}",  # type: ignore[valid-type]
        dependencies=[Depends(write_rate_limit)],
    )
    async def create_item(
        request: Request, response: Response, body: create_schema, ctx: AuthContext = create_dep
    ) -> dict[str, Any]:
        idem_key = idem.request_key(request)
        request_hash = ""
        if idem_key is not None:
            request_hash = idem.fingerprint(request, body.model_dump(mode="json"))
            replay = await idem.find_replay(ctx, request, idem_key, request_hash)
            if replay is not None:
                response.headers["Idempotent-Replayed"] = "true"
                return replay
        values = body.model_dump()
        extras = {k: values.pop(k) for k in spec.transient if k in values}
        await _check_parents(ctx, spec, values, spec.perm("create"))
        if (
            spec.name == "campus"
        ):  # plan limit (enforce mode only); the database trigger also guards it
            await limits.ensure_capacity(ctx.db, ctx.tenant_id, ctx.user_type, "max_campuses")
        values["_extras"] = extras
        if spec.prepare_create:
            await spec.prepare_create(ctx, values, None)
        if spec.validate_ctx:
            await spec.validate_ctx(ctx, values, None)
        if spec.validate:
            await spec.validate(ctx.db, values, None)
        values.pop("_extras")
        item_id = uuid.uuid4()
        actors = {"created_by": ctx.user_id, "updated_by": ctx.user_id} if has_actor else {}
        try:
            ctx.db.add(spec.model(id=item_id, tenant_id=ctx.tenant_id, **values, **actors))
            await ctx.db.flush()
        except IntegrityError as exc:
            await ctx.db.rollback()
            raise integrity_to_conflict(exc, spec.messages) from exc
        if spec.after_create:
            await spec.after_create(ctx, item_id, values, extras)
        await audit(ctx, f"{actor}.created", spec.name, item_id, {"values": _jsonable(values)})
        result = ok(row_to_out(spec, await fetch_row(ctx, spec, item_id)))
        if idem_key is not None:  # stored in the same transaction as the create
            await idem.remember(ctx, request, idem_key, request_hash, 201, result)
        await ctx.db.commit()
        return result

    @router.get("/{item_id}", response_model=Envelope[out], summary=f"Get {spec.name}")  # type: ignore[valid-type]
    async def get_item(item_id: uuid.UUID, ctx: AuthContext = read) -> dict[str, Any]:
        await authorize_item(ctx, spec, spec.perm("read"), item_id)
        if spec.read_filter is not None:
            visible = select(spec.model.id).where(spec.model.id == item_id)  # type: ignore[attr-defined]
            if (await ctx.db.execute(spec.read_filter(ctx, visible))).first() is None:
                raise NotFoundError(f"{spec.name.capitalize()} not found")
        return ok(row_to_out(spec, await fetch_row(ctx, spec, item_id)))

    @router.patch(
        "/{item_id}",
        response_model=Envelope[out],  # type: ignore[valid-type]
        summary=f"Update {spec.name}",
        dependencies=[Depends(write_rate_limit)],
    )
    async def update_item(
        item_id: uuid.UUID, body: update_schema, ctx: AuthContext = update_dep
    ) -> dict[str, Any]:
        await authorize_item(ctx, spec, spec.perm("update"), item_id)
        existing = await ctx.db.get(spec.model, item_id, with_for_update=True)
        if existing is None:
            raise NotFoundError(f"{spec.name.capitalize()} not found")
        changes = body.model_dump(exclude_unset=True)
        expected_version = changes.pop("version", None)
        extras = {k: changes.pop(k) for k in spec.transient if k in changes}
        if has_actor and expected_version is not None and expected_version != existing.version:
            raise ConflictError(
                "This record was changed by someone else. Reload it and try again.",
                code="STALE_VERSION",
            )
        before = _model_dict(existing)
        merged = {**before, **changes, "_extras": extras}
        if spec.validate_ctx:
            await spec.validate_ctx(ctx, merged, existing)
        if spec.validate:
            await spec.validate(ctx.db, merged, existing)
        for key, value in changes.items():
            setattr(existing, key, value)
        if has_actor and changes:
            existing.updated_by = ctx.user_id
            existing.version = existing.version + 1
        try:
            await ctx.db.flush()
        except IntegrityError as exc:
            await ctx.db.rollback()
            raise integrity_to_conflict(exc, spec.messages) from exc
        await audit(
            ctx,
            f"{actor}.updated",
            spec.name,
            item_id,
            {"changes": diff(before, merged, list(changes))},
        )
        await ctx.db.commit()
        return ok(row_to_out(spec, await fetch_row(ctx, spec, item_id)))

    async def _set_status(item_id: uuid.UUID, ctx: AuthContext, status: str) -> dict[str, Any]:
        await authorize_item(
            ctx, spec, spec.perm("activate" if status == "active" else "deactivate"), item_id
        )
        # FOR UPDATE: concurrent changes to this record (and new children, which share-lock it)
        # serialise with the dependency check below.
        item = await ctx.db.get(spec.model, item_id, with_for_update=True)
        if item is None:
            raise NotFoundError(f"{spec.name.capitalize()} not found")
        if item.status != status:
            if status == "inactive":
                impacts = await spec.dependents(ctx.db, item_id) if spec.dependents else []
                reason = blockers_message(
                    impacts, spec.name.replace("_", " "), "Deactivate or move them first."
                )
                if reason is None and spec.deactivate_guard:
                    reason = await spec.deactivate_guard(ctx.db, item_id)
                if reason:
                    await deny(
                        ctx,
                        action="deactivate",
                        entity_type=spec.name,
                        entity_id=item_id,
                        reason=reason,
                        code="HAS_ACTIVE_DEPENDENTS",
                        impacts=impacts,
                    )
                    raise ConflictError(reason, code="HAS_ACTIVE_DEPENDENTS")
            if status == "active" and spec.parent is not None:
                parent = await ctx.db.get(spec.parent.model, getattr(item, spec.parent.field))
                if parent is None or getattr(parent, "status", "active") != "active":
                    raise ConflictError(f"The parent {spec.parent.label} is inactive")
            item.status = status
            if has_actor:
                item.updated_by = ctx.user_id
                item.version = item.version + 1
            if status == "inactive" and spec.after_deactivate:
                await spec.after_deactivate(ctx.db, item)
            await ctx.db.flush()
            await audit(
                ctx,
                f"{actor}.{'activated' if status == 'active' else 'deactivated'}",
                spec.name,
                item_id,
            )
            await ctx.db.commit()
        return ok(row_to_out(spec, await fetch_row(ctx, spec, item_id)))

    if not spec.lifecycle:  # lifecycle resources use dedicated transition endpoints instead

        @router.post(
            "/{item_id}/deactivate",
            response_model=Envelope[out],  # type: ignore[valid-type]
            summary=f"Deactivate {spec.name}",
            dependencies=[Depends(write_rate_limit)],
        )
        async def deactivate_item(
            item_id: uuid.UUID, ctx: AuthContext = deactivate_dep
        ) -> dict[str, Any]:
            return await _set_status(item_id, ctx, "inactive")

        @router.post(
            "/{item_id}/activate",
            response_model=Envelope[out],  # type: ignore[valid-type]
            summary=f"Activate {spec.name}",
            dependencies=[Depends(write_rate_limit)],
        )
        async def activate_item(
            item_id: uuid.UUID, ctx: AuthContext = activate_dep
        ) -> dict[str, Any]:
            return await _set_status(item_id, ctx, "active")

    delete_perm = spec.perms.get("delete") or spec.perm("deactivate")

    @router.delete(
        "/{item_id}",
        status_code=204,
        summary=f"Delete {spec.name} (only when nothing uses it)",
        dependencies=[Depends(write_rate_limit)],
    )
    async def delete_item(
        item_id: uuid.UUID, ctx: AuthContext = Depends(require_permission(delete_perm))
    ) -> Response:
        """Permanent. The database's foreign keys decide whether anything still uses the record:
        if it does the delete is refused and nothing changes (deactivate it instead)."""
        await authorize_item(ctx, spec, delete_perm, item_id)
        item = await ctx.db.get(spec.model, item_id, with_for_update=True)
        if item is None:
            raise NotFoundError(f"{spec.name.capitalize()} not found")
        snapshot = _jsonable(_model_dict(item))
        try:
            if spec.before_delete is not None:
                await spec.before_delete(ctx.db, item)
            await ctx.db.delete(item)
            await ctx.db.flush()
        except IntegrityError as exc:
            await ctx.db.rollback()
            reason = (
                f"This {spec.name.replace('_', ' ')} is still used by other records, so it cannot "
                "be deleted. Deactivate it instead, or remove the records that use it first."
            )
            await deny(
                ctx,
                action="delete",
                entity_type=spec.name,
                entity_id=item_id,
                reason=reason,
                code="IN_USE",
                impacts=[],
            )
            raise ConflictError(reason, code="IN_USE") from exc
        await audit(
            ctx,
            f"{actor}.deleted",
            spec.name,
            item_id,
            {"deleted": True},
            before_state=snapshot,
        )
        await ctx.db.commit()
        return Response(status_code=204)

    if spec.dependents is not None:
        dependents_fn = spec.dependents

        @router.get("/{item_id}/dependents", summary=f"Records that depend on this {spec.name}")
        async def item_dependents(item_id: uuid.UUID, ctx: AuthContext = read) -> dict[str, Any]:
            await authorize_item(ctx, spec, spec.perm("read"), item_id)
            if await ctx.db.get(spec.model, item_id) is None:
                raise NotFoundError(f"{spec.name.capitalize()} not found")
            return ok(payload(await dependents_fn(ctx.db, item_id)))

    return router


def _jsonable(values: dict[str, Any]) -> dict[str, Any]:
    return {
        k: (
            str(v)
            if isinstance(v, uuid.UUID)
            else float(v)
            if isinstance(v, Decimal)
            else v.isoformat()
            if hasattr(v, "isoformat")
            else v
        )
        for k, v in values.items()
    }

"""Draft -> scheduled -> active -> closed lifecycle shared by academic years and semesters.

Each action is its own endpoint with its own permission (``POST /{plural}/{id}/{action}``):

    draft     scheduled -> draft        (update permission)
    schedule  draft     -> scheduled    (update permission)
    activate  scheduled -> active       (activate permission)
    close     draft/scheduled/active -> closed   (close permission)
    reopen    closed    -> active       (activate permission, reason required)

Lifecycle records are tenant-level, so every action needs institution-wide scope. A closed record
is never silently reopened and nothing is deleted when it closes.
"""

import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import APIRouter, Depends

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.institution.crud import (
    Spec,
    authorize_item,
    fetch_row,
    require_unrestricted,
    row_to_out,
)
from app.modules.institution.impact import deny
from app.modules.institution.schemas import TransitionRequest

TRANSITIONS: dict[str, set[str]] = {
    "draft": {"scheduled", "closed"},
    "scheduled": {"draft", "active", "closed"},
    "active": {"closed"},
    "closed": {"active"},  # reopen only
}
# action -> (target status, audit verb)
ACTIONS: dict[str, tuple[str, str]] = {
    "draft": ("draft", "reverted_to_draft"),
    "schedule": ("scheduled", "scheduled"),
    "activate": ("active", "activated"),
    "close": ("closed", "closed"),
    "reopen": ("active", "reopened"),
}

Before = Callable[[AuthContext, Any, str, str], Awaitable[None]]


def add_lifecycle_routes(
    router: APIRouter,
    spec: Spec,
    perms: dict[str, str],
    before: Before | None = None,
    actions: tuple[str, ...] | None = None,
) -> None:
    """Register the transition endpoints for ``spec`` (perms: action -> permission key).

    ``actions`` limits which of the five exist (batches only close and reopen). Tenant-level
    records (``spec.kind is None``) need institution-wide scope; hierarchy records (batches) are
    authorized against the record itself, so a campus-scoped admin can close their own batch.
    """
    out: Any = spec.out_schema

    def make(action: str) -> None:
        target, verb = ACTIONS[action]
        permission = perms[action]

        @router.post(
            f"/{spec.plural}/{{item_id}}/{action}",
            response_model=Envelope[out],
            tags=[spec.plural],
            summary=f"{action.capitalize()} {spec.name}",
            name=f"{spec.name}_{action}",
            dependencies=[Depends(write_rate_limit)],
        )
        async def transition(
            item_id: uuid.UUID,
            body: TransitionRequest | None = None,
            ctx: AuthContext = Depends(require_permission(permission)),
        ) -> dict[str, Any]:
            if spec.kind is None:
                await require_unrestricted(ctx, permission)
            else:
                await authorize_item(ctx, spec, permission, item_id)
            item = await ctx.db.get(spec.model, item_id, with_for_update=True)  # serialise
            if item is None:
                raise NotFoundError(f"{spec.name.replace('_', ' ').capitalize()} not found")
            current = item.status
            reason = (body.reason if body else None) or None

            async def check() -> None:
                if current == "closed" and action != "reopen":
                    raise ConflictError(
                        "A closed record can only be reopened.", code="INVALID_TRANSITION"
                    )
                if action == "reopen" and current != "closed":
                    raise ConflictError(
                        "Only a closed record can be reopened.", code="INVALID_TRANSITION"
                    )
                if current == target or target not in TRANSITIONS.get(current, set()):
                    raise ConflictError(
                        f"Cannot move from {current} to {target}.", code="INVALID_TRANSITION"
                    )
                if action == "reopen" and not reason:
                    raise ValidationFailedError(
                        "Give a reason for reopening",
                        details=[{"field": "reason", "message": "A reason is required"}],
                    )
                if before:
                    await before(ctx, item, target, action)

            try:
                await check()
            except ConflictError as exc:
                await deny(
                    ctx,
                    action=action,
                    entity_type=spec.name,
                    entity_id=item_id,
                    reason=exc.message,
                    code=exc.code,
                    impacts=getattr(exc, "impacts", None),
                )
                raise
            item.status = target
            item.updated_by = ctx.user_id
            item.version = item.version + 1
            await ctx.db.flush()
            await audit(
                ctx,
                f"institution.{spec.name}.{verb}",
                spec.name,
                item_id,
                {"from": current, "to": target, **({"reason": reason} if reason else {})},
            )
            await ctx.db.commit()
            return ok(row_to_out(spec, await fetch_row(ctx, spec, item_id)))

    for action in actions or tuple(ACTIONS):
        make(action)

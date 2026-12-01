"""Institution settings: a registry of known keys (type, default, allowed values) plus the API.

Only overrides are stored (``institution_settings``); a key with no row reads as its default, so
adding a registered key never needs a data migration. Unknown keys and badly typed values are
rejected, and every change is audited with its before/after values.

Each registered key has a real effect somewhere in the backend (named in ``effect``): there are
no decorative settings.
"""

import uuid
from dataclasses import dataclass, field
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.authz.context import AuthContext
from app.authz.dependencies import require_permission
from app.authz.permissions import P
from app.core.errors import ConflictError, ValidationFailedError
from app.core.responses import Envelope, ok
from app.core.schemas import CamelModel, StrictRequest
from app.modules.crud.ratelimit import write_rate_limit
from app.modules.crud.toolkit import audit
from app.modules.institution.models import InstitutionSetting

SettingType = Literal["boolean", "choice"]


@dataclass(frozen=True)
class SettingDef:
    key: str
    group: str
    label: str
    description: str
    type: SettingType
    default: Any
    options: tuple[str, ...] = field(default_factory=tuple)  # for ``choice``
    effect: str = ""  # where the backend honours it (documentation + tests)


REGISTRY: tuple[SettingDef, ...] = (
    SettingDef(
        "academics.nested_departments",
        "Academic structure",
        "Allow sub-departments",
        "When off, departments cannot be given a parent department.",
        "boolean",
        True,
        effect="router._validate_department_parent",
    ),
    SettingDef(
        "academics.require_batch_academic_year",
        "Academic structure",
        "Require an academic year on every batch",
        "When on, a new batch must be linked to an academic year.",
        "boolean",
        False,
        effect="cohorts.prepare_batch",
    ),
    SettingDef(
        "calendar.default_event_visibility",
        "Calendar",
        "Default audience for new events",
        "Used when an event is created without choosing an audience.",
        "choice",
        "all",
        ("all", "staff", "students"),
        effect="events.prepare_event",
    ),
    SettingDef(
        "notifications.lifecycle_emails",
        "Notifications",
        "Email administrators when a year, semester or batch is closed or reopened",
        "Sent by the background worker using the institution's email settings.",
        "boolean",
        False,
        effect="workers.handlers.notify_lifecycle",
    ),
)
BY_KEY: dict[str, SettingDef] = {d.key: d for d in REGISTRY}
assert len(BY_KEY) == len(REGISTRY), "duplicate setting key"


def validate_value(definition: SettingDef, value: Any) -> Any:
    """Return the value if it fits the definition, else raise a field-level error."""
    if definition.type == "boolean":
        if isinstance(value, bool):
            return value
        raise ValidationFailedError(
            "Invalid setting value",
            details=[{"field": definition.key, "message": "Must be true or false"}],
        )
    if isinstance(value, str) and value in definition.options:
        return value
    raise ValidationFailedError(
        "Invalid setting value",
        details=[
            {"field": definition.key, "message": f"Must be one of: {', '.join(definition.options)}"}
        ],
    )


async def get_setting(session: AsyncSession, tenant_id: uuid.UUID, key: str) -> Any:
    """Current value of a registered key (its default when no override exists)."""
    definition = BY_KEY[key]  # KeyError = programming error: only registered keys are read
    row = await session.get(InstitutionSetting, (tenant_id, key))
    return definition.default if row is None else row.value


# ------------------------------------------------------------------------- API
router = APIRouter(prefix="/institution/settings", tags=["settings"])


class SettingOut(CamelModel):
    key: str
    group: str
    label: str
    description: str
    type: str
    options: list[str]
    default: Any
    value: Any
    is_default: bool
    version: int


class SettingChange(StrictRequest):
    key: Annotated[str, Field(min_length=2, max_length=80)]
    value: Any
    version: Annotated[int, Field(ge=1)] | None = None  # optimistic concurrency per key


class SettingsUpdate(StrictRequest):
    items: Annotated[list[SettingChange], Field(min_length=1, max_length=len(REGISTRY))]


async def _rows(session: AsyncSession) -> dict[str, InstitutionSetting]:
    return {r.key: r for r in (await session.execute(select(InstitutionSetting))).scalars()}


def _out(definition: SettingDef, row: InstitutionSetting | None) -> SettingOut:
    return SettingOut(
        key=definition.key,
        group=definition.group,
        label=definition.label,
        description=definition.description,
        type=definition.type,
        options=list(definition.options),
        default=definition.default,
        value=definition.default if row is None else row.value,
        is_default=row is None or row.value == definition.default,
        version=row.version if row is not None else 0,
    )


@router.get("", response_model=Envelope[list[SettingOut]], summary="Institution settings")
async def list_settings(
    ctx: AuthContext = Depends(require_permission(P.SETTINGS_VIEW)),
) -> dict[str, Any]:
    rows = await _rows(ctx.db)
    return ok([_out(d, rows.get(d.key)) for d in REGISTRY])


@router.patch(
    "",
    response_model=Envelope[list[SettingOut]],
    summary="Change institution settings",
    dependencies=[Depends(write_rate_limit)],
)
async def update_settings(
    body: SettingsUpdate, ctx: AuthContext = Depends(require_permission(P.SETTINGS_UPDATE))
) -> dict[str, Any]:
    seen: set[str] = set()
    for change in body.items:
        if change.key in seen:
            raise ValidationFailedError(
                "Duplicate setting",
                details=[{"field": change.key, "message": "Sent more than once"}],
            )
        seen.add(change.key)
        if change.key not in BY_KEY:
            raise ValidationFailedError(
                "Unknown setting",
                details=[{"field": change.key, "message": "This setting does not exist"}],
            )
    rows = await _rows(ctx.db)
    before: dict[str, Any] = {}
    after: dict[str, Any] = {}
    for change in body.items:
        definition = BY_KEY[change.key]
        value = validate_value(definition, change.value)
        row = rows.get(change.key)
        current = definition.default if row is None else row.value
        if change.version is not None and change.version != (row.version if row else 0):
            raise ConflictError(
                "A setting was changed by someone else. Reload and try again.",
                code="STALE_VERSION",
            )
        if value == current:
            continue  # nothing changes: no row, no audit noise
        before[change.key] = current
        after[change.key] = value
        if row is None:
            ctx.db.add(
                InstitutionSetting(
                    tenant_id=ctx.tenant_id,
                    key=change.key,
                    value=value,
                    created_by=ctx.user_id,
                    updated_by=ctx.user_id,
                )
            )
        else:
            row.value = value
            row.updated_by = ctx.user_id
            row.version = row.version + 1
    if after:
        await ctx.db.flush()
        await audit(
            ctx,
            "institution.settings.updated",
            "institution_settings",
            None,
            {"keys": sorted(after)},
            before_state=before,
            after_state=after,
        )
        await ctx.db.commit()
    rows = await _rows(ctx.db)
    return ok([_out(d, rows.get(d.key)) for d in REGISTRY])

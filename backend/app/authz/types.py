"""Plain data types shared by the authorization engine, cache and registries."""

import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Grant:
    """One effective permission with the scope of the role assignment that grants it."""

    permission: str
    scope_type: str  # 'tenant' or a hierarchy/resource scope (campus, department, course, ...)
    scope_id: uuid.UUID | None  # None only for scope_type == 'tenant'


@dataclass(frozen=True)
class ResourceRef:
    """Points at one resource for item-level authorization.

    ``type`` selects the registered scope resolver and policy (for example ``"course"``).
    ``owner_user_id`` is optional and used by ownership policies.
    """

    type: str
    id: uuid.UUID
    owner_user_id: uuid.UUID | None = None


@dataclass
class ScopeFilter:
    """Which resources a user may list for a permission (ABAC for collection endpoints).

    ``unrestricted`` means tenant-wide; otherwise only resources whose ancestry contains one
    of ``ids_by_type`` (e.g. ``{"department": {...}, "course": {...}}``). An empty filter that
    is not unrestricted matches nothing.
    """

    unrestricted: bool = False
    ids_by_type: dict[str, set[uuid.UUID]] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return not self.unrestricted and not any(self.ids_by_type.values())

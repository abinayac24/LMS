"""The authorization decision: a pure function, no database and no HTTP.

`evaluate(subject, action, resource, grants)` answers one question: may this subject perform this
action (a permission code such as `institution.update`) on this resource? Everything is decided
from data handed in, so every rule is unit-testable and the loader/dependency layers stay thin.

Rules (a request is allowed only if some grant passes ALL of them; everything else is denied):

1. CODE: the grant's permission code is the action, or the action's `_all` form. `x.update_all`
   satisfies `x.update` (all records instead of own records); nothing else implies anything. In
   particular `manage` implies no other verb.
2. RESOURCE TYPE: the action's prefix must equal the resource's type, so a grant for one
   resource type can never be spent on another.
3. SCOPE: a platform grant applies everywhere. An organization grant applies only to a resource
   whose organization_id equals the grant's. A workspace grant needs both ids to match. A resource
   that does not state its organization/workspace never matches a tenant grant (fail closed).
   The resource's ids come from a record the server loaded, never from the request.
4. ALLOW-LIST: if the assignment's `resource_ids` has an entry for the resource's type, the
   resource must be named in it ("manage this subject, not all of them"). A resource without an
   id (a collection or a create) cannot be proven to be in the list, so it is denied.
5. OWNERSHIP: for the plain verbs view/update/delete (not `_all`), a resource that has an owner
   may be touched only by that owner. A resource with no owner (owner_id None) has no such limit.
6. CONDITIONS: the permission's own conditions, see `check_conditions`. Unknown condition keys
   deny: a typo in a condition must never widen access.

Whether a grant is still live (assignment ACTIVE, not expired, not deleted, role not deleted) is
the loader's job, so it is decided against the database clock on every request. This module also
refuses an expired grant it is handed, as defence in depth.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

Scope = Literal["platform", "organization", "workspace"]

# The plain verbs that mean "own records" and have an `_all` counterpart in the catalog.
OWNED_VERBS = frozenset({"view", "update", "delete"})
KNOWN_CONDITIONS = frozenset({"status_in", "owner_only"})


@dataclass(frozen=True)
class Subject:
    user_id: UUID


@dataclass(frozen=True)
class Resource:
    """What is being acted on, as loaded by the server (never copied from client input)."""

    type: str
    id: UUID | None = None
    organization_id: UUID | None = None
    workspace_id: UUID | None = None
    owner_id: UUID | None = None
    status: str | None = None


@dataclass(frozen=True)
class Grant:
    """One permission obtained through one role assignment."""

    permission: str
    scope: Scope
    organization_id: UUID | None = None
    workspace_id: UUID | None = None
    # Resource type -> ids the assignment is limited to, e.g. {"subject": ["<uuid>"]}.
    resource_ids: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    conditions: Mapping[str, object] = field(default_factory=dict)
    expires_at: datetime | None = None


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def split_code(code: str) -> tuple[str, str]:
    """`institution.update_all` -> ("institution", "update_all"); raises on a malformed code."""
    resource, dot, verb = code.partition(".")
    if not resource or not dot or not verb or "." in verb:
        raise ValueError(f"malformed permission code: {code!r}")
    return resource, verb


def _satisfying_codes(action: str) -> tuple[frozenset[str], bool]:
    """The grant codes that satisfy `action`, and whether it is an own-records verb."""
    resource, verb = split_code(action)
    if verb in OWNED_VERBS:
        return frozenset({action, f"{resource}.{verb}_all"}), True
    return frozenset({action}), False


def _scope_matches(grant: Grant, resource: Resource) -> bool:
    if grant.scope == "platform":
        return True
    if grant.organization_id is None or resource.organization_id != grant.organization_id:
        return False
    if grant.scope == "organization":
        return True
    return grant.workspace_id is not None and resource.workspace_id == grant.workspace_id


def _allow_list_matches(grant: Grant, resource: Resource) -> bool:
    allowed = grant.resource_ids.get(resource.type)
    if allowed is None:
        return True
    return resource.id is not None and str(resource.id) in allowed


def check_conditions(
    conditions: Mapping[str, object], subject: Subject, resource: Resource
) -> bool:
    """The per-permission ABAC conditions. Supported keys:

    - `status_in`: a list of strings; the resource's status must be one of them.
    - `owner_only`: true; the resource's owner must be the subject (even for an `_all` grant).

    Any other key, or a malformed value, denies.
    """
    for key, value in conditions.items():
        if key not in KNOWN_CONDITIONS:
            return False
        if key == "status_in":
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                return False
            if resource.status is None or resource.status not in value:
                return False
        elif key == "owner_only":
            if value is not True:
                return False
            if resource.owner_id is None or resource.owner_id != subject.user_id:
                return False
    return True


def _grant_decision(
    grant: Grant,
    *,
    subject: Subject,
    resource: Resource,
    owned_verb: bool,
    exact_code: str,
    now: datetime,
) -> str | None:
    """None when `grant` allows the request, otherwise the reason it does not."""
    if grant.expires_at is not None and grant.expires_at <= now:
        return "grant_expired"
    if not _scope_matches(grant, resource):
        return "out_of_scope"
    if not _allow_list_matches(grant, resource):
        return "resource_not_allowed"
    own_records_only = owned_verb and grant.permission == exact_code
    if own_records_only and resource.owner_id not in (None, subject.user_id):
        return "not_owner"
    if not check_conditions(grant.conditions, subject, resource):
        return "condition_failed"
    return None


def evaluate(
    subject: Subject,
    action: str,
    resource: Resource,
    grants: Iterable[Grant],
    *,
    now: datetime | None = None,
) -> Decision:
    """Allow when any grant passes every rule; otherwise deny with the most specific reason."""
    resource_type, _verb = split_code(action)
    if resource.type != resource_type:
        return Decision(False, "resource_type_mismatch")
    codes, owned_verb = _satisfying_codes(action)
    moment = now or datetime.now(UTC)
    reason = "no_permission"
    for grant in grants:
        if grant.permission not in codes:
            continue
        failure = _grant_decision(
            grant,
            subject=subject,
            resource=resource,
            owned_verb=owned_verb,
            exact_code=action,
            now=moment,
        )
        if failure is None:
            return Decision(True, "granted")
        reason = failure
    return Decision(False, reason)

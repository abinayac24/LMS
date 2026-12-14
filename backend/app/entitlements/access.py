"""What a request may do under the institution's plan (Phase 4, enforcement).

Pure functions over the snapshot the console pushed, so every rule can be tested without a database.

Rules (the approved Phase 4 defaults):

* A feature the plan does NOT include is unavailable in every state.
* While the subscription is active or in grace, everything the plan includes works.
* When it is restricted (term and grace over, or suspended / cancelled) each included feature follows
  its own after-grace setting, per audience: `full`, `view_only` (reads work, writes are refused) or
  `hidden`. The `core` feature is never hidden: at most view-only, so an institution can always sign
  in and see its basics.
* Export of a list after grace is allowed only when the plan's export switch is on.
* Sign-in, refresh, logout, change-password, `/auth/me`, the inbox and the console link are not tied to
  a feature (`catalog.features_for` returns ()), so they always work.
* No snapshot, or a snapshot in `report_only` mode, enforces nothing.

STUDENT MESSAGES NEVER NAME THE PLAN: a student only ever learns that something is not available.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.entitlements.catalog import API_PREFIX, WRITE_METHODS, features_for
from app.entitlements.lifecycle import compute_state

FULL = "full"
VIEW_ONLY = "view_only"
HIDDEN = "hidden"

CORE_FEATURE = "core"
# POSTs that only READ (they hand out a short-lived signed URL for a file the user may view).
READ_ONLY_POST_SUFFIXES = ("/access",)

CODE_UNAVAILABLE = "PLAN_FEATURE_UNAVAILABLE"
CODE_READ_ONLY = "PLAN_READ_ONLY"
CODE_SUSPENDED = "LICENSE_SUSPENDED"

# A suspended license makes STAFF read-only everywhere EXCEPT these: signing in and out, the profile,
# changing a password, the notification inbox and the console link. Students are never affected.
SUSPENDED_EXEMPT_SEGMENTS = frozenset({"auth", "health", "internal", "notifications"})
SUSPENDED_STAFF = (
    "This institution's license is suspended, so changes are not possible. Contact your provider."
)

STUDENT_UNAVAILABLE = "This feature is not available."
STUDENT_READ_ONLY = "This feature is read-only right now."


@dataclass(frozen=True)
class Refusal:
    code: str
    message: str
    feature: str


def is_enforced(snapshot: dict[str, Any] | None) -> bool:
    return snapshot is not None and snapshot.get("mode") == "enforce"


def is_suspended(snapshot: dict[str, Any] | None) -> bool:
    """The Super Admin suspended this institution's license (staff become read-only)."""
    return bool(snapshot) and (snapshot or {}).get("license", {}).get("status") == "suspended"


def _suspension_exempt(path: str) -> bool:
    parts = [p for p in path.removeprefix(API_PREFIX).split("/") if p]
    return not parts or parts[0] in SUSPENDED_EXEMPT_SEGMENTS


def effective_access(
    snapshot: dict[str, Any], feature: str, user_type: str, now: datetime | None = None
) -> str:
    """full | view_only | hidden for one feature and audience, ignoring the enforcement mode."""
    entry = snapshot.get("features", {}).get(feature)
    if entry is None:  # unknown to the plan: allowed (same as the console catalogue rule)
        return FULL
    if not entry.get("included", True):
        return HIDDEN
    if compute_state(snapshot, now) != "restricted":
        return FULL
    raw = entry.get("student" if user_type == "student" else "staff", VIEW_ONLY)
    if feature == CORE_FEATURE and raw == HIDDEN:
        return VIEW_ONLY
    return str(raw)


def feature_access_map(
    snapshot: dict[str, Any] | None, user_type: str, now: datetime | None = None
) -> dict[str, str]:
    """Features that are NOT fully available to this audience (absent = full). Empty unless enforcing."""
    if not is_enforced(snapshot):
        return {}
    assert snapshot is not None
    out: dict[str, str] = {}
    for key in snapshot.get("features", {}):
        level = effective_access(snapshot, key, user_type, now)
        if level != FULL:
            out[key] = level
    return out


def _is_write(method: str, path: str) -> bool:
    if method.upper() not in WRITE_METHODS:
        return False
    return not path.rstrip("/").endswith(READ_ONLY_POST_SUFFIXES)


def _message(user_type: str, code: str, restricted: bool) -> str:
    if user_type == "student":
        return STUDENT_READ_ONLY if code == CODE_READ_ONLY else STUDENT_UNAVAILABLE
    if code == CODE_READ_ONLY:
        return (
            "Your institution's plan has ended, so this area is read-only. Contact your provider."
        )
    if restricted:
        return "Your institution's plan has ended, so this area is no longer available. Contact your provider."
    return "This feature is not included in your institution's plan."


def decide(
    snapshot: dict[str, Any] | None,
    method: str,
    path: str,
    user_type: str,
    now: datetime | None = None,
) -> Refusal | None:
    """None when the request may go ahead, otherwise why it is refused."""
    if not is_enforced(snapshot):
        return None
    assert snapshot is not None
    # Suspension is checked BEFORE the feature lookup: it covers every write of every module, also
    # the routes a plan never gates (institution settings, roles, ...). Students keep working.
    if (
        user_type != "student"
        and is_suspended(snapshot)
        and _is_write(method, path)
        and not _suspension_exempt(path)
    ):
        return Refusal(CODE_SUSPENDED, SUSPENDED_STAFF, "license")
    needed = features_for(method, path)
    if not needed:
        return None
    restricted = compute_state(snapshot, now) == "restricted"
    is_export = path.rstrip("/").endswith("/export")
    write = _is_write(method, path)

    if is_export and restricted and not snapshot.get("export_when_restricted", True):
        return Refusal(
            CODE_READ_ONLY, _message(user_type, CODE_READ_ONLY, restricted), "bulk_tools"
        )

    for feature in needed:
        level = effective_access(snapshot, feature, user_type, now)
        included = snapshot.get("features", {}).get(feature, {}).get("included", True)
        if is_export and feature == "bulk_tools" and included:
            # Export after grace is governed by the plan's export switch (checked above), not by the
            # bulk-tools setting, so a plan can keep exports while its import tool is read-only.
            continue
        if level == HIDDEN:
            return Refusal(
                CODE_UNAVAILABLE,
                _message(user_type, CODE_UNAVAILABLE, restricted and included),
                feature,
            )
        if level == VIEW_ONLY and write:
            return Refusal(CODE_READ_ONLY, _message(user_type, CODE_READ_ONLY, True), feature)
    return None

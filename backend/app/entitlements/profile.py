"""The plan information that goes into a signed-in user's profile (login, refresh and /auth/me).

STAFF get the plan summary and the access level of each feature. STUDENTS get only the access level of
the features that are not fully available (the effect), never the plan name, state, dates or limits.
"""

from typing import Any

from app.entitlements import access, lifecycle


def build_block(snapshot: dict[str, Any] | None, user_type: str) -> dict[str, Any] | None:
    if snapshot is None:
        return None
    feature_access = access.feature_access_map(snapshot, user_type)
    if user_type == "student":
        return {"featureAccess": feature_access}
    grace_ends = lifecycle.grace_end(snapshot)
    return {
        "state": lifecycle.compute_state(snapshot),
        "graceEndsAt": grace_ends.isoformat() if grace_ends else None,
        "planCode": snapshot["plan_code"],
        "planName": snapshot["plan_name"],
        "mode": snapshot["mode"],
        "termEnd": snapshot["term_end"],
        "features": {k: bool(v.get("included", True)) for k, v in snapshot["features"].items()},
        "featureAccess": feature_access,
        # Staff only: a suspended license makes every write refuse (the UI shows a banner).
        "licenseSuspended": access.is_suspended(snapshot),
    }

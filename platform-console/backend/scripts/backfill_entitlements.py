# ruff: noqa: E501  (long lines in the usage docstring)
"""One-time, idempotent: give every EXISTING organization the legacy plan and push its entitlements.

    docker compose exec platform-api python -m scripts.backfill_entitlements          # dry run
    docker compose exec platform-api python -m scripts.backfill_entitlements --apply

The legacy plan ("Enterprise (legacy)": every feature, no limits, no end date) keeps institutions that
existed before plans exactly as they are. Organizations that already have a subscription are left
alone (their snapshot is only re-pushed). Safe to run again. The LMS also treats an organization with
no entitlement row as unrestricted, so skipping this script never locks anyone out.

Phase 1 only pushes `report_only` snapshots: nothing is blocked.
"""

import argparse
import sys
from uuid import UUID

from sqlalchemy import text

from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import entitlements, lms_client


def _all_organization_ids() -> list[UUID]:
    ids: list[UUID] = []
    page = 1
    while True:
        result = lms_client.list_organizations(
            q=None, status=None, page=page, page_size=100, sort="created_at", order="asc"
        )
        items = result.get("items", [])
        ids.extend(UUID(str(item["id"])) for item in items)
        if len(items) < 100:
            return ids
        page += 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write (default: report only)")
    args = parser.parse_args()

    with platform_session() as session:
        legacy = session.execute(
            text("SELECT id FROM plans WHERE code = :c"), {"c": entitlements.LEGACY_PLAN_CODE}
        ).scalar_one_or_none()
    if legacy is None:
        print("The legacy plan does not exist. Run the platform migrations first.")
        return 1

    org_ids = _all_organization_ids()
    assigned = pushed = failed = 0
    for org_id in org_ids:
        with platform_session() as session:
            has = session.execute(
                text("SELECT 1 FROM subscriptions WHERE organization_id = :o"), {"o": org_id}
            ).first()
            if has is None:
                print(f"{org_id}: no subscription -> legacy plan")
                if args.apply:
                    entitlements.assign_plan(
                        session, org_id, legacy, actor_id=None, source="legacy"
                    )
                assigned += 1
        if args.apply:
            try:
                entitlements.push_organization(org_id)
                pushed += 1
            except AppError as exc:
                failed += 1
                print(f"{org_id}: push failed ({exc.code})")
    mode = "applied" if args.apply else "dry run (nothing written; use --apply)"
    print(
        f"{len(org_ids)} organizations; {assigned} assigned the legacy plan; "
        f"{pushed} pushed; {failed} failed. {mode}"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

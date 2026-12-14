# ruff: noqa: E501  (long lines in the usage docstring)
"""One-time, idempotent: give every organization that already has a subscription a License Key.

    docker compose exec platform-api python -m scripts.backfill_licenses            # dry run
    docker compose exec platform-api python -m scripts.backfill_licenses --apply

A key is issued only to organizations WITH a subscription (the legacy "Enterprise" plan included);
an organization without a plan gets none. Organizations that already have a license are left alone.
After issuing, the snapshot is re-pushed: a licensed organization is always enforced, so back up the
database first and run the dry run to see who will start being enforced. Safe to run again.
"""

import argparse
import sys
from uuid import UUID

from sqlalchemy import text

from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import entitlements, licenses


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write (default: report only)")
    args = parser.parse_args()

    with platform_session() as session:
        rows = session.execute(
            text(
                "SELECT s.organization_id, p.code AS plan_code, s.enforcement_mode"
                " FROM subscriptions s JOIN plans p ON p.id = s.plan_id"
                " WHERE NOT EXISTS (SELECT 1 FROM licenses l WHERE l.organization_id = s.organization_id)"
                " ORDER BY s.created_at"
            )
        ).all()
    issued = pushed = failed = 0
    for row in rows:
        org_id: UUID = row.organization_id
        print(f"{org_id}: plan {row.plan_code}, mode {row.enforcement_mode} -> license, enforced")
        if not args.apply:
            continue
        with platform_session() as session:
            result = licenses.ensure_license(session, org_id, actor_id=None, reason="backfill")
            issued += 1 if result["created"] else 0
        try:
            entitlements.push_organization(org_id)
            pushed += 1
        except AppError as exc:
            failed += 1
            print(
                f"{org_id}: push failed ({exc.code}); the sweep or any plan change pushes it again"
            )
    mode = "applied" if args.apply else "dry run (nothing written; use --apply)"
    print(
        f"{len(rows)} organizations without a license; {issued} issued; {pushed} pushed; {failed} failed. {mode}"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

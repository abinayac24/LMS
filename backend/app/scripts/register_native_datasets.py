"""Pin the repository's own (native) course packages in the trusted classification store.

    docker compose exec backend python -m app.scripts.register_native_datasets            # dry run (default)
    docker compose exec backend python -m app.scripts.register_native_datasets --apply    # write the pins

What a pin is: an append-only row in ``dataset_source_registrations`` (classification ``native``) holding the
dataset key and the SHA-256 of the exact package file. Under ``DATASET_CLASSIFICATION_STRICT=true`` a package
without external-source markers is importable only when it is pinned, so an operator-reviewed native package
keeps working while an unknown, marker-free package is blocked. A pin is per package VERSION: a new version
of the same dataset is a different SHA-256 and has to be pinned again (run this script again after review).

Safety:
* dry run unless ``--apply``; idempotent (an existing pin of the same key and SHA-256 is left alone);
* the digest is COMPUTED from the package file the catalogue reads, never typed in;
* a package that carries external-source markers, is not import-ready for structural reasons, or whose key
  is registered as external is refused;
* the pin is attributed to a DISABLED, non-login "system baseline" platform administrator row (the table
  requires an actor). That row has an unusable password hash and status ``disabled``, so it can never sign in.
  The operator's identity and the reason are written into the pin's reason text.
Connects as the schema owner (``MIGRATION_DATABASE_URL``) with the platform flag, like the other operator scripts.
"""

import argparse
import asyncio
import sys
from typing import Any

from sqlalchemy import text

from app.core.config import get_settings
from app.db.tenant_context import bind_platform
from app.modules.lms.services import dataset_catalog as catalog
from app.scripts._db import owner_engine, owner_session_factory

DEFAULT_KEYS = ("python-fundamentals", "java-basics", "c-programming")
SYSTEM_EMAIL = "system-native-baseline@agnohire.invalid"
REASON = "Operator baseline: repository-native course package reviewed and pinned by SHA-256 ({operator})"


def _structural_problems(entry: Any) -> list[str]:
    """Problems other than the governance gate itself (which a pin is meant to resolve)."""
    return [
        p.code if hasattr(p, "code") else str(p)
        for p in entry.problems
        if not str(getattr(p, "code", p)).startswith("GOVERNANCE_")
    ]


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--apply", action="store_true", help="write the pins (default: dry run)")
    parser.add_argument(
        "--key",
        action="append",
        help="dataset key (repeatable); default: the three native packages",
    )
    parser.add_argument(
        "--operator", default="operator", help="who reviewed the packages (recorded in the reason)"
    )
    args = parser.parse_args()
    keys = tuple(args.key) if args.key else DEFAULT_KEYS
    # classify by the package's own markers, whatever the strict flag is at the moment of pinning
    settings = get_settings().model_copy(update={"dataset_classification_strict": False})
    entries = {e.key: e for e in await catalog.alist_all(settings)}

    plan: list[tuple[str, str]] = []
    refused = False
    for key in keys:
        entry = entries.get(key)
        if entry is None or not entry.sha256:
            print(f"REFUSED  {key}: not found in the catalogue or its package cannot be read")
            refused = True
            continue
        structural = _structural_problems(entry)
        gov = entry.governance or {}
        if structural:
            print(f"REFUSED  {key}: package is not import-ready ({', '.join(structural)})")
            refused = True
        elif gov.get("required"):
            print(f"REFUSED  {key}: carries external-source markers; it cannot be pinned as native")
            refused = True
        else:
            plan.append((key, entry.sha256))
    if refused:
        return 2

    engine = owner_engine(settings)
    try:
        async with owner_session_factory(engine)() as session:
            await bind_platform(session)
            todo: list[tuple[str, str]] = []
            for key, sha in plan:
                external = await session.scalar(
                    text(
                        "SELECT 1 FROM dataset_source_registrations WHERE dataset_key = :k AND classification = 'external'"
                    ),
                    {"k": key},
                )
                if external:
                    print(f"REFUSED  {key}: registered as an external source; it cannot be native")
                    return 2
                pinned = await session.scalar(
                    text(
                        "SELECT 1 FROM dataset_source_registrations WHERE dataset_key = :k AND classification = 'native' AND package_sha256 = :s"
                    ),
                    {"k": key, "s": sha},
                )
                if pinned:
                    print(f"ok       {key}: already pinned  sha256={sha}")
                else:
                    todo.append((key, sha))
                    print(f"{'PIN' if args.apply else 'would pin'}  {key}: sha256={sha}")
            if not args.apply:
                print("Dry run: nothing written. Re-run with --apply to pin the listed packages.")
                return 0
            if not todo:
                print("Nothing to do.")
                return 0
            actor = await session.scalar(
                text("SELECT id FROM platform_admins WHERE email = :e"), {"e": SYSTEM_EMAIL}
            )
            if actor is None:
                actor = await session.scalar(
                    text(
                        "INSERT INTO platform_admins (email, full_name, password_hash, status) "
                        "VALUES (:e, 'System baseline (no login)', '!', 'disabled') RETURNING id"
                    ),
                    {"e": SYSTEM_EMAIL},
                )
            for key, sha in todo:
                await session.execute(
                    text(
                        "INSERT INTO dataset_source_registrations (dataset_key, classification, package_sha256, reason, registered_by) "
                        "VALUES (:k, 'native', :s, :why, :a)"
                    ),
                    {
                        "k": key,
                        "s": sha,
                        "why": REASON.format(operator=args.operator)[:300],
                        "a": actor,
                    },
                )
            await session.commit()
            print(f"Pinned {len(todo)} package(s).")
            return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

"""Copy objects from PostgreSQL storage (migration 0035) back to the disk store: the rollback tool. Dry run unless ``--apply``.

    python -m app.scripts.copy_postgres_to_storage --root /srv/var/storage            # report only
    python -m app.scripts.copy_postgres_to_storage --root /srv/var/storage --apply

* Writes ``<root>/<storage_key>`` with the SAME keys the database rows already hold (``tenants/<id>/lms/...``), so after
  copying, ``STORAGE_BACKEND=local`` serves every file with no data change.
* NEVER overwrites: an existing file with the same SHA-256 is skipped; one with different content is a CONFLICT and is
  left untouched (there is no overwrite option; move the file away yourself if you really want it replaced).
* Every object is streamed chunk by chunk (memory = one chunk), hashed while it is written and checked against the
  SHA-256 recorded in PostgreSQL; the final name appears only after the check passes (atomic no-clobber link), so a
  failed or interrupted run leaves no half-written file under its real name.
* Objects with a missing chunk or a wrong hash are reported as DAMAGED and not written.
* Source rows are only READ (the runtime role could not change them anyway).
* ``--tenant <slug|id>`` limits the copy to one institution. Exit code 1 on any conflict, damage or failure.
"""

import argparse
import asyncio
import hashlib
import os
import sys
import uuid
from pathlib import Path

from sqlalchemy import text

from app.core.config import get_settings
from app.core.storage_pg import PostgresStorage, StorageIntegrityError
from app.db.session import create_engine, create_session_factory
from app.db.tenant_context import bind_tenant

BLOCK = 1024 * 1024


def _target(root: Path, key: str) -> Path:
    path = (root / key).resolve()
    if (
        not path.is_relative_to(root)
        or path == root
        or any(part == ".." for part in key.split("/"))
    ):
        raise ValueError("storage key escapes the root")
    return path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(BLOCK):
            digest.update(block)
    return digest.hexdigest()


async def _copy_one(store: PostgresStorage, key: str, size: int, sha: str, target: Path) -> str:
    """Returns 'copied' or 'damaged'. Raises on I/O errors."""
    tmp = target.with_name(target.name + f".{uuid.uuid4().hex}.part")
    await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
    digest = hashlib.sha256()
    written = 0
    try:
        with tmp.open("wb") as out:
            if size:
                if not await store.range_complete(key, 0, size - 1):
                    return "damaged"
                async for block in store.iter_range(key, 0, size - 1):
                    digest.update(block)
                    written += len(block)
                    out.write(block)
            out.flush()
            os.fsync(out.fileno())
        if written != size or digest.hexdigest() != sha:
            return "damaged"
        try:
            os.link(tmp, target)  # atomic no-clobber: fails if the name appeared meanwhile
        except FileExistsError:
            return "conflict"
        return "copied"
    except (StorageIntegrityError, FileNotFoundError):
        return "damaged"
    finally:
        tmp.unlink(missing_ok=True)


async def run(root: Path, apply: bool, tenant_filter: str | None) -> int:
    root = await asyncio.to_thread(root.resolve)
    settings = get_settings()
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    store = PostgresStorage(factory)
    stats = {"copied": 0, "skipped_same": 0, "conflict": 0, "damaged": 0, "failed": 0, "bytes": 0}
    async with factory() as session:
        tenants = [
            (r[0], r[1])
            for r in (
                await session.execute(text("SELECT id, slug FROM tenants ORDER BY slug"))
            ).all()
        ]
    if tenant_filter:
        tenants = [t for t in tenants if tenant_filter in (str(t[0]), t[1])]
    for tenant_id, slug in tenants:
        async with factory() as session:
            await bind_tenant(session, tenant_id)
            rows = (
                await session.execute(
                    text(
                        "SELECT storage_key, size_bytes, sha256 FROM storage_objects ORDER BY storage_key"
                    )
                )
            ).all()
            await session.rollback()
        for key, size, sha in rows:
            try:
                target = _target(root, key)
                if target.exists():
                    if (
                        target.stat().st_size == size
                        and await asyncio.to_thread(_sha256, target) == sha
                    ):
                        stats["skipped_same"] += 1
                    else:
                        stats["conflict"] += 1
                        print(f"CONFLICT {key}: a different file already exists; left untouched")
                    continue
                if not apply:
                    if size and not await store.range_complete(key, 0, size - 1):
                        stats["damaged"] += 1
                        print(f"DAMAGED {key}: chunk missing in PostgreSQL")
                    else:
                        stats["copied"] += 1
                        stats["bytes"] += size
                    continue
                outcome = await _copy_one(store, key, size, sha, target)
                if outcome == "copied":
                    if _sha256(target) != sha:  # final re-read from disk
                        stats["failed"] += 1
                        print(f"VERIFY FAILED {key}")
                        continue
                    stats["copied"] += 1
                    stats["bytes"] += size
                else:
                    stats[outcome] += 1
                    print(f"{outcome.upper()} {key}")
            except Exception as exc:  # noqa: BLE001 - one bad object must not stop the rest
                stats["failed"] += 1
                print(f"FAILED {key}: {type(exc).__name__}")
        print(f"-- {slug}: {len(rows)} objects")
    await engine.dispose()
    print(("APPLIED " if apply else "DRY RUN ") + " ".join(f"{k}={v}" for k, v in stats.items()))
    return 1 if stats["conflict"] or stats["damaged"] or stats["failed"] else 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--root", type=Path, required=True, help="disk storage root to write into")
    parser.add_argument("--apply", action="store_true", help="write files (default is a dry run)")
    parser.add_argument("--tenant", help="only this institution (slug or id)")
    args = parser.parse_args()
    sys.exit(asyncio.run(run(args.root, args.apply, args.tenant)))


if __name__ == "__main__":
    main()

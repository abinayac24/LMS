"""Copy objects from the disk store into PostgreSQL storage (migration 0035). Dry run unless ``--apply``.

    python -m app.scripts.copy_storage_to_postgres --root /srv/var/storage            # report only
    python -m app.scripts.copy_storage_to_postgres --root /srv/var/storage --apply

* Reads ``<root>/tenants/<tenant_id>/...`` and writes the SAME keys through ``PostgresStorage`` (the runtime role,
  tenant-bound per object, so forced RLS applies). Source files are only READ: nothing on disk is moved or deleted.
* Idempotent: an object already stored with the same SHA-256 is skipped; one with a DIFFERENT hash is reported as a
  conflict and left untouched unless ``--overwrite`` is given. Every copied object is re-read and re-hashed.
* Tenants that do not exist in the target database are skipped and reported (never created).
* Exit code 1 when anything conflicted, failed or failed verification.
"""

import argparse
import asyncio
import hashlib
import sys
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy import text

from app.core.config import get_settings
from app.core.storage_pg import PostgresStorage
from app.db.session import create_engine, create_session_factory

BLOCK = 1024 * 1024


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(BLOCK):
            digest.update(block)
    return digest.hexdigest()


async def _blocks(path: Path) -> AsyncIterator[bytes]:
    with path.open("rb") as handle:
        while block := await asyncio.to_thread(handle.read, BLOCK):
            yield block


async def run(root: Path, apply: bool, overwrite: bool, max_gb: int) -> int:
    settings = get_settings()
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    store = PostgresStorage(factory)
    async with factory() as session:
        known = {str(r[0]) for r in (await session.execute(text("SELECT id FROM tenants"))).all()}
    stats = {
        "copied": 0,
        "skipped_same": 0,
        "conflict": 0,
        "bad_tenant": 0,
        "failed": 0,
        "bytes": 0,
    }
    for tenant_dir in sorted((root / "tenants").glob("*")):
        if not tenant_dir.is_dir():
            continue
        try:
            tenant = str(uuid.UUID(tenant_dir.name))
        except ValueError:
            continue
        files = sorted(
            p for p in tenant_dir.rglob("*") if p.is_file() and not p.name.endswith(".part")
        )
        if tenant not in known:
            stats["bad_tenant"] += len(files)
            print(f"SKIP tenant {tenant}: not in the target database ({len(files)} files)")
            continue
        for path in files:
            key = path.relative_to(root).as_posix()
            size = path.stat().st_size
            try:
                sha = await asyncio.to_thread(_sha256, path)
                if await store.exists(key):
                    existing = await store._meta(key)  # noqa: SLF001 - (size, chunk_size, sha256)
                    if existing[2] == sha and existing[0] == size:
                        stats["skipped_same"] += 1
                        continue
                    if not overwrite:
                        stats["conflict"] += 1
                        print(
                            f"CONFLICT {key}: different content already stored; use --overwrite to replace"
                        )
                        continue
                if not apply:
                    stats["copied"] += 1
                    stats["bytes"] += size
                    continue
                written, written_sha = await store.put_stream(
                    key, _blocks(path), max_bytes=max_gb << 30
                )
                if written != size or written_sha != sha or not await store.verify(key):
                    stats["failed"] += 1
                    print(f"VERIFY FAILED {key}")
                    continue
                stats["copied"] += 1
                stats["bytes"] += size
            except Exception as exc:  # noqa: BLE001 - one bad object must not stop the rest
                stats["failed"] += 1
                print(f"FAILED {key}: {type(exc).__name__}")
    await engine.dispose()
    print(("APPLIED " if apply else "DRY RUN ") + " ".join(f"{k}={v}" for k, v in stats.items()))
    return 1 if stats["conflict"] or stats["failed"] else 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--root", type=Path, required=True, help="disk storage root (contains tenants/)"
    )
    parser.add_argument("--apply", action="store_true", help="write (default is a dry run)")
    parser.add_argument(
        "--overwrite", action="store_true", help="replace objects whose content differs"
    )
    parser.add_argument("--max-gb", type=int, default=2, help="per-object size cap while streaming")
    args = parser.parse_args()
    sys.exit(asyncio.run(run(args.root, args.apply, args.overwrite, args.max_gb)))


if __name__ == "__main__":
    main()

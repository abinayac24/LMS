"""PostgresStorage (migration 0035) against a real database. Runs only with ``PG_STORAGE_TESTS=1``.

It needs a database already migrated to 0035 and the runtime role in DATABASE_URL (``lms_app``). It never creates or
deletes tenants: it borrows two existing institutions and removes only its own ``tenants/<id>/pgtest/...`` objects.
"""

import hashlib
import os
import random
import time
import uuid
from collections.abc import AsyncIterator

import pytest
from app.core.config import Settings
from app.core.storage import StorageLimitExceeded, get_storage, tenant_key
from app.core.storage_pg import PostgresStorage, StorageIntegrityError
from app.db.session import create_engine, create_session_factory
from app.db.tenant_context import bind_tenant
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.skipif(
    os.environ.get("PG_STORAGE_TESTS") != "1", reason="needs PG_STORAGE_TESTS=1 and a 0035 database"
)

SMALL = 65536  # smallest allowed chunk: forces many chunks from small payloads


@pytest.fixture
async def env():  # type: ignore[no-untyped-def]
    settings = Settings()  # type: ignore[call-arg]
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    async with factory() as s:
        ids = [
            r[0]
            for r in (await s.execute(text("SELECT id FROM tenants ORDER BY id LIMIT 2"))).all()
        ]
    assert len(ids) == 2, "the test database needs at least two institutions"
    store = PostgresStorage(factory, chunk_size=SMALL)
    yield store, factory, ids[0], ids[1]
    for tid in ids:
        async with factory() as s:
            await bind_tenant(s, tid)
            await s.execute(
                text("DELETE FROM storage_objects WHERE storage_key LIKE :p"),
                {"p": f"tenants/{tid}/pgtest/%"},
            )
            await s.commit()
    await engine.dispose()


def _blob(n: int, seed: int = 1) -> bytes:
    return random.Random(seed).randbytes(n)  # noqa: S311 - test data, not security


async def _stream(data: bytes, step: int = 100_000) -> AsyncIterator[bytes]:
    for i in range(0, len(data), step):
        yield data[i : i + step]


async def test_roundtrip_checksum_and_empty_object(env) -> None:  # type: ignore[no-untyped-def]
    store, _f, a, _b = env
    key = tenant_key(a, "pgtest", "doc.bin")
    data = _blob(300_000)  # ~5 chunks, last one partial
    await store.put(key, data, "application/octet-stream")
    assert await store.exists(key) and await store.size(key) == len(data)
    assert await store.get(key) == data and await store.verify(key)
    empty = tenant_key(a, "pgtest", "empty.bin")
    await store.put(empty, b"")
    assert (
        await store.size(empty) == 0 and await store.get(empty) == b"" and await store.verify(empty)
    )
    assert not await store.exists(tenant_key(a, "pgtest", "missing"))
    with pytest.raises(FileNotFoundError):
        await store.get(tenant_key(a, "pgtest", "missing"))


async def test_range_reads_match_slices_across_chunk_boundaries(env) -> None:  # type: ignore[no-untyped-def]
    store, _f, a, _b = env
    key = tenant_key(a, "pgtest", "video.mp4")
    data = _blob(10 * SMALL + 1234, seed=7)
    size, sha = await store.put_stream(key, _stream(data), max_bytes=len(data))
    assert size == len(data) and sha == hashlib.sha256(data).hexdigest()
    cases = [
        (0, 0),
        (0, SMALL - 1),
        (SMALL - 1, SMALL),
        (SMALL, 2 * SMALL - 1),
        (5, 3 * SMALL + 9),
        (len(data) - 1, len(data) - 1),
        (len(data) - 10, len(data) - 1),
        (0, len(data) - 1),
    ]
    for start, end in cases:
        got = b"".join([b async for b in store.iter_range(key, start, end)])
        assert got == data[start : end + 1], (start, end)
    with pytest.raises(ValueError):
        _ = [b async for b in store.iter_range(key, 0, len(data))]


async def test_failed_or_oversized_write_leaves_old_object_untouched(env) -> None:  # type: ignore[no-untyped-def]
    store, factory, a, _b = env
    key = tenant_key(a, "pgtest", "keep.bin")
    await store.put(key, b"original")
    with pytest.raises(StorageLimitExceeded):
        await store.put_stream(key, _stream(_blob(500_000)), max_bytes=100_000)

    async def boom() -> AsyncIterator[bytes]:
        yield _blob(200_000)
        raise RuntimeError("client disconnected")

    with pytest.raises(RuntimeError):
        await store.put_stream(key, boom(), max_bytes=10**9)
    assert await store.get(key) == b"original"  # whole upload rolled back
    async with factory() as s:
        await bind_tenant(s, a)
        n = (
            await s.execute(
                text("SELECT count(*) FROM storage_object_chunks WHERE storage_key=:k"), {"k": key}
            )
        ).scalar_one()
    assert n == 1


async def test_replace_compose_and_delete(env) -> None:  # type: ignore[no-untyped-def]
    store, factory, a, _b = env
    key = tenant_key(a, "pgtest", "obj.bin")
    await store.put(key, _blob(200_000, 1))
    await store.put(key, b"new")
    assert await store.get(key) == b"new"
    parts = []
    whole = b""
    for i in range(1, 4):
        p = tenant_key(a, "pgtest", f"part-{i}")
        blob = _blob(90_000 + i, i)
        await store.put(p, blob)
        parts.append(p)
        whole += blob
    out = tenant_key(a, "pgtest", "composed.bin")
    size, sha = await store.compose(out, parts)
    assert (
        size == len(whole)
        and sha == hashlib.sha256(whole).hexdigest()
        and await store.get(out) == whole
    )
    await store.delete(out)
    await store.delete(out)  # idempotent
    assert not await store.exists(out)
    async with factory() as s:
        await bind_tenant(s, a)
        left = (
            await s.execute(
                text("SELECT count(*) FROM storage_object_chunks WHERE storage_key=:k"), {"k": out}
            )
        ).scalar_one()
    assert left == 0  # chunks went with the object


async def test_tenant_isolation_and_immutability(env) -> None:  # type: ignore[no-untyped-def]
    store, factory, a, b = env
    key = tenant_key(a, "pgtest", "secret.bin")
    await store.put(key, b"institution A only")
    # institution B's session sees nothing of A's rows
    async with factory() as s:
        await bind_tenant(s, b)
        assert (
            await s.execute(
                text("SELECT count(*) FROM storage_objects WHERE storage_key=:k"), {"k": key}
            )
        ).scalar_one() == 0
        assert (
            await s.execute(
                text("SELECT count(*) FROM storage_object_chunks WHERE storage_key=:k"), {"k": key}
            )
        ).scalar_one() == 0
    # an unbound session sees nothing at all
    async with factory() as s:
        assert (await s.execute(text("SELECT count(*) FROM storage_objects"))).scalar_one() == 0
    # B cannot write A's key (RLS), and cannot delete it
    async with factory() as s:
        await bind_tenant(s, b)
        with pytest.raises(DBAPIError):
            await s.execute(
                text(
                    "INSERT INTO storage_objects (tenant_id, storage_key, size_bytes, sha256, chunk_size, chunk_count) VALUES (:t,:k,0,:h,65536,0)"
                ),
                {"t": a, "k": key + "x", "h": "0" * 64},
            )
        await s.rollback()
        await s.execute(text("DELETE FROM storage_objects WHERE storage_key=:k"), {"k": key})
        await s.commit()
    assert await store.get(key) == b"institution A only"
    # a row may not describe another institution's path (CHECK), and the runtime role cannot UPDATE (no grant)
    async with factory() as s:
        await bind_tenant(s, a)
        with pytest.raises(DBAPIError):
            await s.execute(
                text(
                    "INSERT INTO storage_objects (tenant_id, storage_key, size_bytes, sha256, chunk_size, chunk_count) VALUES (:t,:k,0,:h,65536,0)"
                ),
                {"t": a, "k": f"tenants/{b}/pgtest/x", "h": "0" * 64},
            )
        await s.rollback()
        with pytest.raises(DBAPIError):
            await s.execute(
                text("UPDATE storage_objects SET size_bytes = 1 WHERE storage_key=:k"), {"k": key}
            )
        await s.rollback()
    with pytest.raises(ValueError):
        await store.get("not-a-tenant-key")


async def test_missing_chunk_is_detected(env) -> None:  # type: ignore[no-untyped-def]
    store, factory, a, _b = env
    key = tenant_key(a, "pgtest", "damaged.bin")
    await store.put(key, _blob(3 * SMALL))
    async with (
        factory() as s
    ):  # the runtime role may delete a chunk row (it can delete the object): simulate damage
        await bind_tenant(s, a)
        await s.execute(
            text("DELETE FROM storage_object_chunks WHERE storage_key=:k AND chunk_index=1"),
            {"k": key},
        )
        await s.commit()
    with pytest.raises(StorageIntegrityError):
        await store.get(key)


async def test_large_video_streams_in_4mib_chunks_and_get_storage_selects_postgres(env) -> None:  # type: ignore[no-untyped-def]
    _s, factory, a, _b = env
    store = PostgresStorage(factory)  # default 4 MiB chunks
    key = tenant_key(a, "pgtest", "lecture.mp4")
    data = _blob(21 * 1024 * 1024 + 77, seed=3)  # 6 chunks
    t0 = time.perf_counter()
    size, sha = await store.put_stream(key, _stream(data, 1 << 20), max_bytes=len(data))
    t_write = time.perf_counter() - t0
    assert size == len(data) and sha == hashlib.sha256(data).hexdigest()
    start, end = 9 * 1024 * 1024 + 5, 9 * 1024 * 1024 + 5 + 2 * 1024 * 1024  # a seek in the middle
    t0 = time.perf_counter()
    got = b"".join([b async for b in store.iter_range(key, start, end)])
    t_range = time.perf_counter() - t0
    assert got == data[start : end + 1] and await store.verify(key)
    print(f"\n21 MiB write {t_write:.2f}s, 2 MiB mid-file Range {t_range:.3f}s")
    settings = Settings(storage_backend="postgres")  # type: ignore[call-arg]
    assert isinstance(get_storage(settings), PostgresStorage)
    assert uuid.UUID(str(a))


async def test_range_complete_detects_a_missing_chunk_before_streaming(env) -> None:  # type: ignore[no-untyped-def]
    store, factory, a, _b = env
    key = tenant_key(a, "pgtest", "gap.bin")
    await store.put(key, _blob(4 * SMALL, seed=9))
    assert await store.range_complete(key, 0, 4 * SMALL - 1)
    async with factory() as s:
        await bind_tenant(s, a)
        await s.execute(
            text("DELETE FROM storage_object_chunks WHERE storage_key=:k AND chunk_index=2"),
            {"k": key},
        )
        await s.commit()
    assert await store.range_complete(key, 0, 2 * SMALL - 1)  # chunks 0-1 are intact
    assert not await store.range_complete(key, 0, 4 * SMALL - 1)  # chunk 2 is gone
    assert not await store.range_complete(key, 2 * SMALL, 2 * SMALL + 5)
    assert not await store.range_complete(key, 0, 4 * SMALL)  # past the end

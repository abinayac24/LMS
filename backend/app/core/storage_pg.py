"""PostgreSQL object storage (chunked BYTEA). Selected only by ``STORAGE_BACKEND=postgres`` (default is ``local``).

Implements the same ``ObjectStorage`` protocol and the same ``tenants/<tenant_id>/...`` keys as the disk and S3
adapters, so callers do not change. Every operation runs in its OWN tenant-bound session (``bind_tenant``) so the
forced RLS policies of migration 0035 apply; the tenant is read from the key's second segment, exactly as the key
builder (``tenant_key``) produced it, and a row whose key does not belong to its tenant cannot exist (CHECK).

* Writes (``put_stream``/``put``/``compose``) are ONE transaction: old object deleted, chunks inserted in
  ``chunk_size`` pieces, object row (size, SHA-256) inserted LAST (deferred foreign key). An object is therefore
  visible only when complete; any error rolls everything back. Memory use is one chunk.
* ``iter_range`` reads only the chunks that overlap the byte range and slices them in SQL (``substring``), so HTTP
  Range requests on large videos transfer just what was asked, one short transaction per chunk.
* ``get`` verifies the stored SHA-256; ``verify`` re-hashes an object without holding it in memory.
"""

import hashlib
import re
import uuid
from collections.abc import AsyncIterator, Sequence

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.storage import StorageLimitExceeded
from app.db.tenant_context import bind_tenant

CHUNK_SIZE = 4 * 1024 * 1024
_KEY = re.compile(r"^tenants/([0-9a-fA-F-]{36})/.+$")


class StorageIntegrityError(Exception):
    """Stored bytes no longer match the recorded SHA-256."""


def _tenant_of(key: str) -> uuid.UUID:
    match = _KEY.match(key)
    if match is None:
        raise ValueError("PostgreSQL storage keys must look like tenants/<tenant_id>/...")
    return uuid.UUID(match.group(1))


class PostgresStorage:
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], *, chunk_size: int = CHUNK_SIZE
    ) -> None:
        if not 65536 <= chunk_size <= 16 * 1024 * 1024:
            raise ValueError("chunk_size must be between 64 KiB and 16 MiB")
        self._factory = session_factory
        self.chunk_size = chunk_size

    async def _open(self, key: str) -> AsyncSession:
        session = self._factory()
        try:
            await bind_tenant(session, _tenant_of(key))
        except BaseException:
            await session.close()
            raise
        return session

    async def _meta(self, key: str) -> tuple[int, int, str]:
        session = await self._open(key)
        try:
            row = (
                await session.execute(
                    text(
                        "SELECT size_bytes, chunk_size, sha256 FROM storage_objects "
                        "WHERE tenant_id = :t AND storage_key = :k"
                    ),
                    {"t": _tenant_of(key), "k": key},
                )
            ).first()
        finally:
            await session.rollback()
            await session.close()
        if row is None:
            raise FileNotFoundError(key)
        return int(row[0]), int(row[1]), str(row[2])

    # ------------------------------------------------------------------ whole-object API
    async def put(self, key: str, data: bytes, content_type: str | None = None) -> None:
        async def one() -> AsyncIterator[bytes]:
            yield data

        await self._write(key, one(), max_bytes=len(data), content_type=content_type)

    async def get(self, key: str) -> bytes:
        size, _cs, sha = await self._meta(key)
        out = bytearray()
        async for block in self.iter_range(key, 0, size - 1) if size else _empty():
            out.extend(block)
        if hashlib.sha256(out).hexdigest() != sha:
            raise StorageIntegrityError(key)
        return bytes(out)

    async def delete(self, key: str) -> None:
        session = await self._open(key)
        try:
            await session.execute(
                text("DELETE FROM storage_objects WHERE tenant_id = :t AND storage_key = :k"),
                {"t": _tenant_of(key), "k": key},
            )
            await session.commit()
        except BaseException:
            await session.rollback()
            raise
        finally:
            await session.close()

    async def exists(self, key: str) -> bool:
        try:
            await self._meta(key)
        except FileNotFoundError:
            return False
        return True

    async def size(self, key: str) -> int:
        return (await self._meta(key))[0]

    # ------------------------------------------------------------------ streaming API
    async def put_stream(
        self, key: str, chunks: AsyncIterator[bytes], *, max_bytes: int
    ) -> tuple[int, str]:
        return await self._write(key, chunks, max_bytes=max_bytes, content_type=None)

    async def compose(self, key: str, part_keys: Sequence[str]) -> tuple[int, str]:
        async def parts() -> AsyncIterator[bytes]:
            for part in part_keys:
                size = await self.size(part)
                if size:
                    async for block in self.iter_range(part, 0, size - 1):
                        yield block

        return await self._write(key, parts(), max_bytes=1 << 62, content_type=None)

    async def iter_range(self, key: str, start: int, end: int) -> AsyncIterator[bytes]:
        size, chunk_size, _sha = await self._meta(key)
        if start < 0 or end < start or end >= size:
            raise ValueError("Range outside the object")
        tenant = _tenant_of(key)
        for index in range(start // chunk_size, end // chunk_size + 1):
            base = index * chunk_size
            lo = max(start, base) - base  # first byte inside this chunk (0-based)
            hi = min(end, base + chunk_size - 1) - base  # last byte inside this chunk
            session = await self._open(key)
            try:
                value = (
                    await session.execute(
                        text(
                            "SELECT substring(data FROM CAST(:a AS integer) FOR CAST(:n AS integer)) "
                            "FROM storage_object_chunks "
                            "WHERE tenant_id = :t AND storage_key = :k AND chunk_index = :i"
                        ),
                        {"a": lo + 1, "n": hi - lo + 1, "t": tenant, "k": key, "i": index},
                    )
                ).scalar_one_or_none()
            finally:
                await session.rollback()
                await session.close()
            if value is None:
                raise StorageIntegrityError(f"{key}: chunk {index} is missing")
            yield bytes(value)

    async def range_complete(self, key: str, start: int, end: int) -> bool:
        """True when every chunk row covering bytes start..end exists (one cheap COUNT, no data read).

        The HTTP layer calls it BEFORE sending headers, so a damaged object becomes a clean error response
        instead of a connection that dies half-way through a stream."""
        size, chunk_size, _sha = await self._meta(key)
        if start < 0 or end < start or end >= size:
            return False
        first, last = start // chunk_size, end // chunk_size
        session = await self._open(key)
        try:
            found = (
                await session.execute(
                    text(
                        "SELECT count(*) FROM storage_object_chunks WHERE tenant_id = :t AND "
                        "storage_key = :k AND chunk_index BETWEEN :a AND :b"
                    ),
                    {"t": _tenant_of(key), "k": key, "a": first, "b": last},
                )
            ).scalar_one()
        finally:
            await session.rollback()
            await session.close()
        return int(found) == last - first + 1

    async def verify(self, key: str) -> bool:
        """Re-hash the stored bytes and compare with the recorded SHA-256 (never loads the object whole)."""
        size, _cs, sha = await self._meta(key)
        digest = hashlib.sha256()
        if size:
            async for block in self.iter_range(key, 0, size - 1):
                digest.update(block)
        return digest.hexdigest() == sha

    # ------------------------------------------------------------------ internals
    async def _write(
        self,
        key: str,
        source: AsyncIterator[bytes],
        *,
        max_bytes: int,
        content_type: str | None,
    ) -> tuple[int, str]:
        tenant = _tenant_of(key)
        session = await self._open(key)
        digest = hashlib.sha256()
        size = 0
        index = 0
        buffer = bytearray()

        async def flush(block: bytes) -> None:
            nonlocal index
            await session.execute(
                text(
                    "INSERT INTO storage_object_chunks (tenant_id, storage_key, chunk_index, data) "
                    "VALUES (:t, :k, :i, :d)"
                ),
                {"t": tenant, "k": key, "i": index, "d": block},
            )
            index += 1

        try:
            await session.execute(
                text("DELETE FROM storage_objects WHERE tenant_id = :t AND storage_key = :k"),
                {"t": tenant, "k": key},
            )
            async for piece in source:
                size += len(piece)
                if size > max_bytes:
                    raise StorageLimitExceeded
                digest.update(piece)
                buffer.extend(piece)
                while len(buffer) >= self.chunk_size:
                    await flush(bytes(buffer[: self.chunk_size]))
                    del buffer[: self.chunk_size]
            if buffer:
                await flush(bytes(buffer))
            sha = digest.hexdigest()
            await session.execute(
                text(
                    "INSERT INTO storage_objects (tenant_id, storage_key, size_bytes, sha256, chunk_size, "
                    "chunk_count, content_type) VALUES (:t, :k, :s, :h, :c, :n, :ct)"
                ),
                {
                    "t": tenant,
                    "k": key,
                    "s": size,
                    "h": sha,
                    "c": self.chunk_size,
                    "n": index,
                    "ct": content_type,
                },
            )
            await session.commit()
        except BaseException:
            await session.rollback()
            raise
        finally:
            await session.close()
        return size, sha


async def _empty() -> AsyncIterator[bytes]:
    return
    yield b""  # pragma: no cover - makes this an async generator

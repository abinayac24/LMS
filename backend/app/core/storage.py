"""Object-storage abstraction (logos; LMS learning resources stream through it since Sprint 1C).

Callers depend on the ``ObjectStorage`` protocol and build keys with ``tenant_key`` so every object
lives under ``tenants/<tenant_id>/...``. Development uses ``LocalDiskStorage``. Production uses the
S3-compatible adapter in ``storage_s3.py`` (AWS S3, MinIO, R2 ...; signed requests over httpx, no SDK); an
incomplete S3 configuration raises instead of silently falling back to local disk.
"""

import asyncio
import hashlib
import re
import uuid
from collections.abc import AsyncIterator, Sequence
from pathlib import Path
from typing import Protocol

from app.core.config import Settings

_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


CHUNK = 64 * 1024


class StorageLimitExceeded(Exception):
    """A streamed object grew past the allowed size; nothing was kept."""


class ObjectStorage(Protocol):
    # whole-object API (logos, small files)
    async def put(self, key: str, data: bytes, content_type: str | None = None) -> None: ...
    async def get(self, key: str) -> bytes: ...
    async def delete(self, key: str) -> None: ...
    async def exists(self, key: str) -> bool: ...

    # streaming API (learning resources): nothing is ever held in memory as a whole
    async def put_stream(
        self, key: str, chunks: AsyncIterator[bytes], *, max_bytes: int
    ) -> tuple[int, str]:
        """Store a stream; returns (size, sha256 hex). Raises StorageLimitExceeded past max_bytes."""
        ...

    async def compose(self, key: str, part_keys: Sequence[str]) -> tuple[int, str]:
        """Concatenate stored parts, in order, into one object; returns (size, sha256 hex)."""
        ...

    def iter_range(self, key: str, start: int, end: int) -> AsyncIterator[bytes]:
        """Bytes start..end INCLUSIVE, in chunks."""
        ...

    async def size(self, key: str) -> int: ...


def tenant_key(tenant_id: uuid.UUID, *parts: str) -> str:
    """``tenants/<tenant_id>/a/b``: every segment is validated, so keys cannot escape the prefix."""
    if not parts:
        raise ValueError("A storage key needs at least one path segment")
    for part in parts:
        if not _SEGMENT.match(part) or part in {".", ".."}:
            raise ValueError(f"Invalid storage key segment: {part!r}")
    return "/".join(("tenants", str(tenant_id), *parts))


class LocalDiskStorage:
    """Files under a root directory (development / tests). Keys are checked against the root."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root) or path == self.root:
            raise ValueError("Storage key escapes the storage root")
        return path

    async def put(self, key: str, data: bytes, content_type: str | None = None) -> None:
        path = self._path(key)

        def write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        await asyncio.to_thread(write)

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread(self._path(key).read_bytes)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._path(key).unlink, True)

    async def exists(self, key: str) -> bool:
        return await asyncio.to_thread(self._path(key).is_file)

    # ------------------------------------------------------------------ streaming
    async def put_stream(
        self, key: str, chunks: AsyncIterator[bytes], *, max_bytes: int
    ) -> tuple[int, str]:
        path = self._path(key)
        tmp = path.with_name(path.name + ".part")
        digest = hashlib.sha256()
        size = 0
        await asyncio.to_thread(tmp.parent.mkdir, parents=True, exist_ok=True)
        handle = await asyncio.to_thread(tmp.open, "wb")
        try:
            async for chunk in chunks:
                size += len(chunk)
                if size > max_bytes:
                    raise StorageLimitExceeded
                digest.update(chunk)
                await asyncio.to_thread(handle.write, chunk)
            await asyncio.to_thread(handle.close)
            await asyncio.to_thread(tmp.replace, path)
        except BaseException:
            await asyncio.to_thread(handle.close)
            await asyncio.to_thread(tmp.unlink, True)
            raise
        return size, digest.hexdigest()

    async def compose(self, key: str, part_keys: Sequence[str]) -> tuple[int, str]:
        path = self._path(key)
        sources = [self._path(k) for k in part_keys]

        def run() -> tuple[int, str]:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".part")
            digest = hashlib.sha256()
            size = 0
            try:
                with tmp.open("wb") as out:
                    for source in sources:
                        with source.open("rb") as src:
                            while block := src.read(CHUNK):
                                digest.update(block)
                                size += len(block)
                                out.write(block)
                tmp.replace(path)
            except BaseException:
                tmp.unlink(missing_ok=True)
                raise
            return size, digest.hexdigest()

        return await asyncio.to_thread(run)

    async def iter_range(self, key: str, start: int, end: int) -> AsyncIterator[bytes]:
        path = self._path(key)
        handle = await asyncio.to_thread(path.open, "rb")
        try:
            await asyncio.to_thread(handle.seek, start)
            remaining = end - start + 1
            while remaining > 0:
                block = await asyncio.to_thread(handle.read, min(CHUNK, remaining))
                if not block:
                    break
                remaining -= len(block)
                yield block
        finally:
            await asyncio.to_thread(handle.close)

    async def size(self, key: str) -> int:
        return int((await asyncio.to_thread(self._path(key).stat)).st_size)


_PG_STORAGE: dict[str, ObjectStorage] = {}


def get_storage(settings: Settings) -> ObjectStorage:
    if settings.storage_backend == "local":
        return LocalDiskStorage(settings.storage_local_root)
    if settings.storage_backend == "postgres":
        # one engine per database URL; imported lazily so the other backends need none of it
        url = settings.database_url.get_secret_value()
        if url not in _PG_STORAGE:
            from app.core.storage_pg import PostgresStorage
            from app.db.session import create_engine, create_session_factory

            _PG_STORAGE[url] = PostgresStorage(create_session_factory(create_engine(settings)))
        return _PG_STORAGE[url]
    from app.core.storage_s3 import S3Storage  # imported lazily: the local backend needs none of it

    missing = [
        name
        for name, value in (
            ("STORAGE_S3_BUCKET", settings.storage_s3_bucket),
            ("STORAGE_S3_ACCESS_KEY", settings.storage_s3_access_key),
            ("STORAGE_S3_SECRET_KEY", settings.storage_s3_secret_key),
        )
        if not value
    ]
    if missing:
        raise RuntimeError("STORAGE_BACKEND=s3 needs " + ", ".join(missing))
    assert (
        settings.storage_s3_bucket
        and settings.storage_s3_access_key
        and settings.storage_s3_secret_key
    )
    return S3Storage(
        bucket=settings.storage_s3_bucket,
        access_key=settings.storage_s3_access_key.get_secret_value(),
        secret_key=settings.storage_s3_secret_key.get_secret_value(),
        region=settings.storage_s3_region or "us-east-1",
        endpoint=settings.storage_s3_endpoint,
        path_style=settings.storage_s3_path_style,
        sse=settings.storage_s3_sse,
    )

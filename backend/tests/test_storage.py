import asyncio
import uuid
from pathlib import Path

import pytest
from app.core.config import Settings
from app.core.storage import LocalDiskStorage, get_storage, tenant_key


def test_tenant_keys_are_prefixed_and_validated() -> None:
    tid = uuid.uuid4()
    assert tenant_key(tid, "logos", "a.png") == f"tenants/{tid}/logos/a.png"
    for bad in ("..", ".", "a/b", "", "/abs", "x" * 200, ".hidden"):
        with pytest.raises(ValueError):
            tenant_key(tid, "logos", bad)
    with pytest.raises(ValueError):
        tenant_key(tid)


def test_local_storage_roundtrip_and_cannot_escape_root(tmp_path: Path) -> None:
    async def run() -> None:
        store = LocalDiskStorage(tmp_path)
        key = tenant_key(uuid.uuid4(), "logos", "logo.png")
        assert not await store.exists(key)
        await store.put(key, b"png-bytes", "image/png")
        assert await store.exists(key) and await store.get(key) == b"png-bytes"
        await store.delete(key)
        await store.delete(key)  # idempotent
        assert not await store.exists(key)
        for evil in ("../outside", "tenants/../../outside", ""):
            with pytest.raises(ValueError):
                await store.put(evil, b"x")

    asyncio.run(run())


def test_backend_selection() -> None:
    base = {
        "database_url": "postgresql+asyncpg://u:p@h/d",
        "redis_url": "redis://r/0",
        "jwt_access_secret": "a" * 40,
        "jwt_refresh_secret": "b" * 40,
    }
    assert isinstance(get_storage(Settings(**base)), LocalDiskStorage)  # type: ignore[arg-type]
    # the S3 adapter exists now: an incomplete configuration is refused (never a silent fall-back to local disk) ...
    with pytest.raises(RuntimeError, match="STORAGE_S3_BUCKET"):
        get_storage(Settings(**base, storage_backend="s3"))  # type: ignore[arg-type]
    # ... and a complete one selects it
    from app.core.storage_s3 import S3Storage

    configured = Settings(
        **base,  # type: ignore[arg-type]
        storage_backend="s3",
        storage_s3_bucket="bkt",
        storage_s3_access_key="ak",  # type: ignore[arg-type]
        storage_s3_secret_key="sk",  # type: ignore[arg-type]
    )
    assert isinstance(get_storage(configured), S3Storage)

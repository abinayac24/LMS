"""Unit tests for Sprint 1C building blocks (no database): streaming storage, file types, tokens."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
from app.core.config import Settings
from app.core.storage import LocalDiskStorage, StorageLimitExceeded, tenant_key
from app.modules.auth.tokens import create_access_token, decode_access_token
from app.modules.lms.file_access import _parse_range
from app.modules.lms.file_tokens import _key, create_file_token, decode_file_token
from app.modules.lms.filetypes import (
    BY_EXTENSION,
    clean_filename,
    content_disposition,
    file_type_for,
)

BASE = {
    "database_url": "postgresql+asyncpg://u:p@h/d",
    "redis_url": "redis://r/0",
    "jwt_access_secret": "a" * 40,
    "jwt_refresh_secret": "b" * 40,
}


def settings() -> Settings:
    return Settings(**BASE)  # type: ignore[arg-type]


async def chunks(*blocks: bytes):  # type: ignore[no-untyped-def]
    for block in blocks:
        yield block


# ------------------------------------------------------------------ streaming storage
def test_streaming_put_compose_and_range_reads(tmp_path: Path) -> None:
    async def run() -> None:
        store = LocalDiskStorage(tmp_path)
        tid = uuid.uuid4()
        parts = [b"a" * 1000, b"b" * 1000, b"c" * 500]
        keys = []
        for i, data in enumerate(parts, start=1):
            key = tenant_key(tid, "lms", "uploads", "f1", f"part-{i}")
            size, digest = await store.put_stream(
                key, chunks(data[:300], data[300:]), max_bytes=1000
            )
            assert size == len(data) and len(digest) == 64
            keys.append(key)
        final = tenant_key(tid, "lms", "files", "f1")
        size, digest = await store.compose(final, keys)
        assert size == 2500 and await store.size(final) == 2500
        whole = b"".join(parts)
        import hashlib

        assert digest == hashlib.sha256(whole).hexdigest()

        async def read(start: int, end: int) -> bytes:
            return b"".join([c async for c in store.iter_range(final, start, end)])

        assert await read(0, 2499) == whole
        assert await read(995, 1004) == whole[995:1005]
        assert await read(2490, 2499) == whole[2490:]

    asyncio.run(run())


def test_streaming_put_enforces_the_limit_and_keeps_nothing(tmp_path: Path) -> None:
    async def run() -> None:
        store = LocalDiskStorage(tmp_path)
        key = tenant_key(uuid.uuid4(), "lms", "uploads", "f", "part-1")
        with pytest.raises(StorageLimitExceeded):
            await store.put_stream(key, chunks(b"x" * 600, b"y" * 600), max_bytes=1000)
        assert not await store.exists(key)
        assert not await asyncio.to_thread(
            lambda: list(tmp_path.rglob("*.part"))
        )  # no temp file left

    asyncio.run(run())


# ------------------------------------------------------------------ file types
def test_allowed_types_and_magic_bytes() -> None:
    assert file_type_for("pdf").matches(b"%PDF-1.7 ...")
    assert not file_type_for("pdf").matches(b"MZ\x90\x00 exe")
    assert file_type_for("docx").matches(b"PK\x03\x04...")
    assert file_type_for("doc").matches(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")
    assert file_type_for("mp4").matches(b"\x00\x00\x00\x18ftypisom")
    assert file_type_for("webm").matches(b"\x1a\x45\xdf\xa3rest")
    assert file_type_for("png").matches(b"\x89PNG\r\n\x1a\nrest")
    assert file_type_for("webp").matches(b"RIFF\x00\x00\x00\x00WEBPVP8 ")
    assert file_type_for("txt").matches("héllo".encode()) and not file_type_for("txt").matches(
        b"a\x00b"
    )
    for bad in ("svg", "html", "htm", "js", "exe", "zip", "php", "swf", "xml"):
        with pytest.raises(ValueError):
            file_type_for(bad)
    # only PDF, images and video are displayed by the browser; Office files are download-only
    assert BY_EXTENSION["pdf"].inline and BY_EXTENSION["mp4"].inline
    assert not BY_EXTENSION["docx"].inline and not BY_EXTENSION["txt"].inline


def test_filenames_are_cleaned() -> None:
    assert clean_filename("..\\..\\evil/../Report v2.PDF") == ("Report v2.PDF", "pdf")
    assert clean_filename('a"b<c>.docx') == ("a_b_c_.docx", "docx")
    assert clean_filename("  lecture.mp4  ")[1] == "mp4"
    for bad in ("", "noextension", "..", "///"):
        with pytest.raises(ValueError):
            clean_filename(bad)
    assert "attachment" in content_disposition("a.docx", inline=False)
    assert content_disposition("é.pdf", inline=True).startswith("inline;")


def test_range_header_parsing() -> None:
    assert _parse_range("bytes=0-99", 1000) == (0, 99)
    assert _parse_range("bytes=900-", 1000) == (900, 999)
    assert _parse_range("bytes=-100", 1000) == (900, 999)
    assert _parse_range("bytes=0-5000", 1000) == (0, 999)  # clipped
    assert _parse_range("bytes=0-1,5-6", 1000) is None  # multiple ranges: whole file
    assert _parse_range("items=0-1", 1000) is None
    assert _parse_range("bytes=abc", 1000) is None
    for unsatisfiable in ("bytes=1000-", "bytes=2000-3000", "bytes=50-10"):
        with pytest.raises(ValueError):
            _parse_range(unsatisfiable, 1000)


# ------------------------------------------------------------------ tokens
def test_file_tokens_are_not_interchangeable_with_access_tokens() -> None:
    s = settings()
    ids = {k: uuid.uuid4() for k in ("t", "u", "m", "s", "f")}
    token, expires = create_file_token(
        s,
        tenant_id=ids["t"],
        user_id=ids["u"],
        membership_id=ids["m"],
        session_id=ids["s"],
        file_id=ids["f"],
        purpose="view",
    )
    claims = decode_file_token(s, token)
    assert (claims.tenant_id, claims.user_id, claims.file_id, claims.purpose) == (
        ids["t"],
        ids["u"],
        ids["f"],
        "view",
    )
    assert expires > datetime.now(UTC)
    # a file token is not an access token ...
    with pytest.raises(Exception):  # noqa: B017, PT011
        decode_access_token(s, token)
    # ... and an access token is not a file token
    access, _ = create_access_token(
        s,
        user_id=ids["u"],
        tenant_id=ids["t"],
        membership_id=ids["m"],
        session_id=ids["s"],
        user_type="staff",
    )
    with pytest.raises(Exception):  # noqa: B017, PT011
        decode_file_token(s, access)
    # tampering and expiry are rejected
    with pytest.raises(Exception):  # noqa: B017, PT011
        decode_file_token(s, token[:-3] + "abc")
    past = datetime.now(UTC) - timedelta(seconds=5)
    expired = jwt.encode(
        {
            "typ": "lms-file", "sub": str(ids["u"]), "tid": str(ids["t"]), "mid": str(ids["m"]),
            "sid": str(ids["s"]), "fid": str(ids["f"]), "pur": "view", "iss": s.jwt_issuer,
            "aud": "agnohire-lms-file", "iat": past - timedelta(seconds=60), "exp": past,
        },
        _key(s),
        algorithm="HS256",
    )  # fmt: skip
    with pytest.raises(Exception):  # noqa: B017, PT011
        decode_file_token(s, expired)

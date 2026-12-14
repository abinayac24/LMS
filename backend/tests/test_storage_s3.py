"""S3-compatible storage adapter: signature correctness against AWS's published example, then every ObjectStorage
operation against an in-memory fake S3 server (httpx.MockTransport) that RE-VERIFIES each request signature and payload
hash, so a wrong signature, a wrong hash or an unsigned payload fails the test. No network, no credentials."""

import datetime as dt
import hashlib
import uuid
from collections.abc import AsyncIterator
from urllib.parse import unquote

import httpx
import pytest
from app.core.config import Settings
from app.core.storage import StorageLimitExceeded, get_storage, tenant_key
from app.core.storage_s3 import EMPTY_SHA256, S3Storage, StorageError, sign_v4

AK = "AKIAIOSFODNN7EXAMPLE"
SK = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"  # AWS documentation example key (not a real credential)
NOW = dt.datetime(2013, 5, 24, 0, 0, 0, tzinfo=dt.UTC)


def test_sigv4_matches_the_published_aws_get_object_example() -> None:
    out = sign_v4(
        method="GET",
        canonical_uri="/test.txt",
        query="",
        headers={"host": "examplebucket.s3.amazonaws.com", "range": "bytes=0-9"},
        payload_hash=EMPTY_SHA256,
        access_key=AK,
        secret_key=SK,
        region="us-east-1",
        now=NOW,
    )
    assert out["authorization"] == (
        "AWS4-HMAC-SHA256 Credential=AKIAIOSFODNN7EXAMPLE/20130524/us-east-1/s3/aws4_request, "
        "SignedHeaders=host;range;x-amz-content-sha256;x-amz-date, "
        "Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41"
    )


class FakeS3:
    """Verifies every request exactly as S3 would (same signer, independent of the client's own call path)."""

    def __init__(self, *, fail_first: int = 0) -> None:
        self.objects: dict[str, bytes] = {}
        self.seen: list[tuple[str, str, dict[str, str]]] = []
        self.fail_first = fail_first

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.fail_first > 0:
            self.fail_first -= 1
            return httpx.Response(503)
        headers = {k.lower(): v for k, v in request.headers.items()}
        auth = headers["authorization"]
        signed_names = auth.split("SignedHeaders=")[1].split(",")[0].split(";")
        body = request.read()
        claimed = headers["x-amz-content-sha256"]
        assert claimed != "UNSIGNED-PAYLOAD"
        assert claimed == (hashlib.sha256(body).hexdigest() if body else EMPTY_SHA256), (
            "payload hash mismatch"
        )
        amz = dt.datetime.strptime(headers["x-amz-date"], "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.UTC)
        expected = sign_v4(
            method=request.method,
            canonical_uri=request.url.raw_path.decode().split("?")[0],
            query="",
            headers={
                n: headers[n]
                for n in signed_names
                if n not in ("x-amz-date", "x-amz-content-sha256")
            },
            payload_hash=claimed,
            access_key=AK,
            secret_key=SK,
            region="us-east-1",
            now=amz,
        )["authorization"]
        if expected != auth:
            return httpx.Response(403, text="SignatureDoesNotMatch")
        path = unquote(request.url.path)
        key = path.split("/", 2)[2] if path.startswith("/bkt/") else path.lstrip("/")
        self.seen.append((request.method, key, headers))
        if request.method == "PUT":
            self.objects[key] = body
            return httpx.Response(200)
        if request.method == "DELETE":
            self.objects.pop(key, None)
            return httpx.Response(204)
        if key not in self.objects:
            return httpx.Response(404)
        data = self.objects[key]
        if request.method == "HEAD":
            return httpx.Response(200, headers={"content-length": str(len(data))})
        if "range" in headers:
            a, b = headers["range"].removeprefix("bytes=").split("-")
            return httpx.Response(206, content=data[int(a) : int(b) + 1])
        return httpx.Response(200, content=data)


def make(fake: FakeS3, **kw: object) -> S3Storage:
    client = httpx.AsyncClient(transport=httpx.MockTransport(fake.handler))
    args: dict[str, object] = dict(
        bucket="bkt",
        access_key=AK,
        secret_key=SK,
        region="us-east-1",
        endpoint="http://s3.test",
        client=client,
        clock=lambda: NOW,
        retries=2,
    )
    args.update(kw)
    return S3Storage(**args)  # type: ignore[arg-type]


async def chunks(*parts: bytes) -> AsyncIterator[bytes]:
    for p in parts:
        yield p


KEY = tenant_key(uuid.uuid4(), "moodle", "originals", "a.mbz")


async def test_put_get_exists_size_delete_round_trip() -> None:
    fake = FakeS3()
    s3 = make(fake)
    assert not await s3.exists(KEY)
    await s3.put(KEY, b"hello world", "application/octet-stream")
    assert await s3.exists(KEY) and await s3.size(KEY) == 11
    assert await s3.get(KEY) == b"hello world"
    await s3.delete(KEY)
    assert not await s3.exists(KEY)
    await s3.delete(KEY)  # deleting a missing object is not an error
    with pytest.raises(FileNotFoundError):
        await s3.get(KEY)
    with pytest.raises(FileNotFoundError):
        await s3.size(KEY)


async def test_put_stream_returns_size_and_sha256_and_stores_the_bytes() -> None:
    fake = FakeS3()
    s3 = make(fake)
    size, digest = await s3.put_stream(KEY, chunks(b"abc", b"def"), max_bytes=100)
    assert (size, digest) == (6, hashlib.sha256(b"abcdef").hexdigest())
    assert fake.objects[KEY] == b"abcdef"


async def test_a_stream_over_the_cap_is_refused_and_nothing_is_stored() -> None:
    fake = FakeS3()
    s3 = make(fake)
    with pytest.raises(StorageLimitExceeded):
        await s3.put_stream(KEY, chunks(b"a" * 60, b"b" * 60), max_bytes=100)
    assert KEY not in fake.objects


async def test_large_streamed_object_is_uploaded_with_a_correct_signed_hash() -> None:
    fake = FakeS3()
    s3 = make(fake)
    block = b"x" * (1024 * 1024)
    size, digest = await s3.put_stream(
        KEY, chunks(*[block] * 9), max_bytes=20 * 1024 * 1024
    )  # > 8 MiB: streamed path
    assert size == 9 * 1024 * 1024 and digest == hashlib.sha256(block * 9).hexdigest()
    assert len(fake.objects[KEY]) == size


async def test_compose_joins_parts_in_order_and_reports_size_and_hash() -> None:
    fake = FakeS3()
    s3 = make(fake)
    parts = [KEY + f".part{n}" for n in (1, 2, 3)]
    for part, data in zip(parts, (b"one-", b"two-", b"three"), strict=True):
        await s3.put(part, data)
    size, digest = await s3.compose(KEY, parts)
    assert (size, digest) == (13, hashlib.sha256(b"one-two-three").hexdigest())
    assert fake.objects[KEY] == b"one-two-three"


async def test_iter_range_reads_only_the_requested_bytes() -> None:
    fake = FakeS3()
    s3 = make(fake)
    await s3.put(KEY, b"0123456789")
    got = b"".join([c async for c in s3.iter_range(KEY, 2, 5)])
    assert got == b"2345"
    with pytest.raises(FileNotFoundError):
        _ = [c async for c in s3.iter_range(KEY + "x", 0, 1)]


async def test_a_bad_signature_is_refused_not_ignored() -> None:
    fake = FakeS3()
    s3 = make(fake, secret_key="not-the-secret")
    with pytest.raises(StorageError) as exc:
        await s3.put(KEY, b"x")
    assert exc.value.status == 403
    assert "not-the-secret" not in str(exc.value) and "not-the-secret" not in repr(s3)


async def test_transient_5xx_is_retried_then_succeeds_and_persistent_5xx_raises() -> None:
    fake = FakeS3(fail_first=2)
    s3 = make(fake, retries=2)
    await s3.put(KEY, b"ok")
    assert fake.objects[KEY] == b"ok"
    fake2 = FakeS3(fail_first=10)
    with pytest.raises(StorageError):
        await make(fake2, retries=1).put(KEY, b"x")


async def test_server_side_encryption_header_is_sent_and_signed_on_writes_only() -> None:
    fake = FakeS3()
    s3 = make(fake, sse="AES256")
    await s3.put(KEY, b"x")
    await s3.get(KEY)
    put = next(h for m, _, h in fake.seen if m == "PUT")
    get = next(h for m, _, h in fake.seen if m == "GET")
    assert (
        put["x-amz-server-side-encryption"] == "AES256"
        and "x-amz-server-side-encryption" in put["authorization"]
    )
    assert "x-amz-server-side-encryption" not in get


async def test_keys_cannot_escape_and_no_public_url_is_ever_built() -> None:
    s3 = make(FakeS3())
    for bad in ("", "/abs", "tenants/../x"):
        with pytest.raises(ValueError):
            await s3.get(bad)
    assert not hasattr(s3, "presign") and not hasattr(s3, "public_url")


def test_virtual_hosted_and_path_style_addressing() -> None:
    aws = S3Storage(bucket="bkt", access_key=AK, secret_key=SK, region="eu-west-1")
    assert (
        aws._target("tenants/a/b c")[0] == "https://bkt.s3.eu-west-1.amazonaws.com/tenants/a/b%20c"
    )
    ps = S3Storage(bucket="bkt", access_key=AK, secret_key=SK, endpoint="https://minio.local:9000")
    assert ps._target("k")[0] == "https://minio.local:9000/bkt/k"
    vh = S3Storage(
        bucket="bkt",
        access_key=AK,
        secret_key=SK,
        endpoint="https://r2.example.com",
        path_style=False,
    )
    assert vh._target("k")[0] == "https://bkt.r2.example.com/k"


def _settings(**over: object) -> Settings:
    base: dict[str, object] = dict(
        env="test",
        database_url="postgresql+asyncpg://u:p@h/d",
        redis_url="redis://r:6379/0",
        jwt_access_secret="a" * 40,
        jwt_refresh_secret="b" * 40,
        storage_backend="s3",
    )
    base.update(over)
    return Settings(**base)  # type: ignore[arg-type]


def test_get_storage_builds_the_adapter_and_refuses_incomplete_configuration() -> None:
    ok = get_storage(
        _settings(storage_s3_bucket="bkt", storage_s3_access_key="ak", storage_s3_secret_key="sk")
    )
    assert isinstance(ok, S3Storage) and "sk" not in repr(ok)
    with pytest.raises(RuntimeError, match="STORAGE_S3_SECRET_KEY"):
        get_storage(_settings(storage_s3_bucket="bkt", storage_s3_access_key="ak"))
    with pytest.raises(RuntimeError, match="STORAGE_S3_BUCKET"):
        get_storage(_settings())

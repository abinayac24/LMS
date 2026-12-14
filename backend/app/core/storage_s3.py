"""S3-compatible object storage (AWS S3, MinIO, Cloudflare R2 ...) implementing ``ObjectStorage``.

No SDK: requests are signed with AWS Signature Version 4 using the standard library and sent with ``httpx`` (already
a runtime dependency), so this adds no dependency and no image rebuild.

Security properties
* Every request is signed over the exact payload hash (``x-amz-content-sha256`` is the real SHA-256, never
  ``UNSIGNED-PAYLOAD``), so a body altered in transit is rejected by the server.
* Keys come from ``tenant_key`` (``tenants/<tenant_id>/...``); nothing here builds a public or pre-signed URL: bytes
  are only ever read through the API's own authorised routes. Quarantined originals are never exposed.
* Optional server-side encryption (``storage_s3_sse``: ``AES256`` or ``aws:kms``) is sent on every write.
* Credentials are ``SecretStr`` settings; they are never logged, never put in an exception message.
* Streams are spooled to an anonymous temporary file while hashing (size-capped), then uploaded in one signed PUT,
  so memory stays bounded and a failed upload leaves no object.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import hmac
import tempfile
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import IO, Any
from urllib.parse import quote

import httpx

from app.core.storage import CHUNK, StorageLimitExceeded

EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
_RETRY_STATUS = {500, 502, 503, 504}


class StorageError(Exception):
    """The object store refused or failed a request. Carries the status, never a credential."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


def _hmac(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()


def sign_v4(
    *,
    method: str,
    canonical_uri: str,
    query: str,
    headers: Mapping[str, str],
    payload_hash: str,
    access_key: str,
    secret_key: str,
    region: str,
    now: dt.datetime,
) -> dict[str, str]:
    """Return ``headers`` plus ``x-amz-date``, ``x-amz-content-sha256`` and ``Authorization`` (SigV4, service s3)."""
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    day = amz_date[:8]
    out = {k.lower(): " ".join(str(v).split()) for k, v in headers.items()}
    out["x-amz-date"] = amz_date
    out["x-amz-content-sha256"] = payload_hash
    names = sorted(out)
    canonical_headers = "".join(f"{n}:{out[n]}\n" for n in names)
    signed = ";".join(names)
    canonical_request = "\n".join(
        (method, canonical_uri, query, canonical_headers, signed, payload_hash)
    )
    scope = f"{day}/{region}/s3/aws4_request"
    to_sign = "\n".join(
        (
            "AWS4-HMAC-SHA256",
            amz_date,
            scope,
            hashlib.sha256(canonical_request.encode()).hexdigest(),
        )
    )
    k = _hmac(("AWS4" + secret_key).encode(), day)
    k = _hmac(k, region)
    k = _hmac(k, "s3")
    k = _hmac(k, "aws4_request")
    signature = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    out["authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, SignedHeaders={signed}, Signature={signature}"
    )
    return out


class S3Storage:
    def __init__(
        self,
        *,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str = "us-east-1",
        endpoint: str | None = None,
        path_style: bool = True,
        sse: str = "",
        client: httpx.AsyncClient | None = None,
        clock: Callable[[], dt.datetime] | None = None,
        retries: int = 2,
    ) -> None:
        if not bucket or not access_key or not secret_key:
            raise ValueError("S3 storage needs a bucket, an access key and a secret key")
        self.bucket = bucket
        self._access = access_key
        self._secret = secret_key
        self.region = region
        self.endpoint = (endpoint or "").rstrip("/") or None
        self.path_style = path_style  # only consulted when a custom endpoint is set; AWS itself always uses virtual-hosted style
        self.sse = sse
        self._client = client
        self._own_client = client is None
        self._clock = clock or (lambda: dt.datetime.now(dt.UTC))
        self._retries = max(0, retries)

    def __repr__(self) -> str:  # never show credentials
        return (
            f"S3Storage(bucket={self.bucket!r}, region={self.region!r}, endpoint={self.endpoint!r})"
        )

    # ------------------------------------------------------------------ plumbing
    def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and self._own_client:
            await self._client.aclose()
            self._client = None

    def _target(self, key: str) -> tuple[str, str, str]:
        """(url, host header, canonical uri) for ``key``."""
        if not key or key.startswith("/") or ".." in key.split("/"):
            raise ValueError("Invalid storage key")
        encoded = quote(key, safe="/-_.~")
        if self.endpoint:
            base = self.endpoint
            host = base.split("://", 1)[-1]
            if self.path_style:
                uri = f"/{self.bucket}/{encoded}"
                return f"{base}{uri}", host, uri
            scheme = base.split("://", 1)[0]
            vhost = f"{self.bucket}.{host}"
            return f"{scheme}://{vhost}/{encoded}", vhost, f"/{encoded}"
        host = f"{self.bucket}.s3.{self.region}.amazonaws.com"
        return f"https://{host}/{encoded}", host, f"/{encoded}"

    def _signed(
        self, method: str, key: str, payload_hash: str, extra: Mapping[str, str] | None = None
    ) -> tuple[str, dict[str, str]]:
        url, host, uri = self._target(key)
        headers = {"host": host, **(extra or {})}
        if self.sse and method in {"PUT"}:
            headers["x-amz-server-side-encryption"] = self.sse
        return url, sign_v4(
            method=method,
            canonical_uri=uri,
            query="",
            headers=headers,
            payload_hash=payload_hash,
            access_key=self._access,
            secret_key=self._secret,
            region=self.region,
            now=self._clock(),
        )

    async def _send(
        self, method: str, key: str, *, body: bytes = b"", extra: Mapping[str, str] | None = None
    ) -> httpx.Response:
        payload_hash = hashlib.sha256(body).hexdigest() if body else EMPTY_SHA256
        last: Exception | None = None
        for attempt in range(self._retries + 1):
            url, headers = self._signed(
                method, key, payload_hash, extra
            )  # fresh timestamp per attempt
            try:
                response = await self._http().request(
                    method, url, headers=headers, content=body or None
                )
            except httpx.TransportError as exc:
                last = exc
                await asyncio.sleep(0.2 * (attempt + 1))
                continue
            if response.status_code in _RETRY_STATUS and attempt < self._retries:
                await asyncio.sleep(0.2 * (attempt + 1))
                continue
            return response
        raise StorageError("The object store could not be reached") from last

    @staticmethod
    def _check(response: httpx.Response, ok: Sequence[int]) -> None:
        if response.status_code not in ok:
            raise StorageError(
                f"Object store answered {response.status_code}", response.status_code
            )

    # ------------------------------------------------------------------ ObjectStorage
    async def put(self, key: str, data: bytes, content_type: str | None = None) -> None:
        extra = {"content-type": content_type} if content_type else {}
        self._check(await self._send("PUT", key, body=data, extra=extra), (200, 201))

    async def get(self, key: str) -> bytes:
        response = await self._send("GET", key)
        if response.status_code == 404:
            raise FileNotFoundError(key)
        self._check(response, (200,))
        return response.content

    async def delete(self, key: str) -> None:
        self._check(await self._send("DELETE", key), (200, 202, 204, 404))

    async def exists(self, key: str) -> bool:
        response = await self._send("HEAD", key)
        if response.status_code == 404:
            return False
        self._check(response, (200,))
        return True

    async def size(self, key: str) -> int:
        response = await self._send("HEAD", key)
        if response.status_code == 404:
            raise FileNotFoundError(key)
        self._check(response, (200,))
        return int(response.headers["content-length"])

    # ---- streaming: spool + hash, then one signed PUT
    async def _upload_file(self, key: str, spool: IO[bytes], size: int, digest: str) -> None:
        def reader() -> bytes:
            spool.seek(0)
            return spool.read()

        if size <= 8 * 1024 * 1024:
            body = await asyncio.to_thread(reader)
            await self._put_signed(key, body, digest)
            return

        async def chunks() -> AsyncIterator[bytes]:
            await asyncio.to_thread(spool.seek, 0)
            while block := await asyncio.to_thread(spool.read, CHUNK):
                yield block

        last: Exception | None = None
        for attempt in range(self._retries + 1):
            url, headers = self._signed("PUT", key, digest, {"content-length": str(size)})
            try:
                response = await self._http().request("PUT", url, headers=headers, content=chunks())
            except httpx.TransportError as exc:
                last = exc
                await asyncio.sleep(0.2 * (attempt + 1))
                continue
            if response.status_code in _RETRY_STATUS and attempt < self._retries:
                await asyncio.sleep(0.2 * (attempt + 1))
                continue
            self._check(response, (200, 201))
            return
        raise StorageError("The object store could not be reached") from last

    async def _put_signed(self, key: str, body: bytes, digest: str) -> None:
        last: Exception | None = None
        for attempt in range(self._retries + 1):
            url, headers = self._signed("PUT", key, digest, {"content-length": str(len(body))})
            try:
                response = await self._http().request("PUT", url, headers=headers, content=body)
            except httpx.TransportError as exc:
                last = exc
                await asyncio.sleep(0.2 * (attempt + 1))
                continue
            if response.status_code in _RETRY_STATUS and attempt < self._retries:
                await asyncio.sleep(0.2 * (attempt + 1))
                continue
            self._check(response, (200, 201))
            return
        raise StorageError("The object store could not be reached") from last

    async def put_stream(
        self, key: str, chunks: AsyncIterator[bytes], *, max_bytes: int
    ) -> tuple[int, str]:
        digest = hashlib.sha256()
        size = 0
        spool: Any = await asyncio.to_thread(tempfile.TemporaryFile)
        try:
            async for chunk in chunks:
                size += len(chunk)
                if size > max_bytes:
                    raise StorageLimitExceeded
                digest.update(chunk)
                await asyncio.to_thread(spool.write, chunk)
            hexdigest = digest.hexdigest()
            await self._upload_file(key, spool, size, hexdigest)
        finally:
            await asyncio.to_thread(spool.close)
        return size, hexdigest

    async def compose(self, key: str, part_keys: Sequence[str]) -> tuple[int, str]:
        digest = hashlib.sha256()
        size = 0
        spool: Any = await asyncio.to_thread(tempfile.TemporaryFile)
        try:
            for part in part_keys:
                async for block in self._stream_get(part, None):
                    digest.update(block)
                    size += len(block)
                    await asyncio.to_thread(spool.write, block)
            hexdigest = digest.hexdigest()
            await self._upload_file(key, spool, size, hexdigest)
        finally:
            await asyncio.to_thread(spool.close)
        return size, hexdigest

    async def _stream_get(
        self, key: str, byte_range: tuple[int, int] | None
    ) -> AsyncIterator[bytes]:
        extra = {"range": f"bytes={byte_range[0]}-{byte_range[1]}"} if byte_range else None
        url, headers = self._signed("GET", key, EMPTY_SHA256, extra)
        async with self._http().stream("GET", url, headers=headers) as response:
            if response.status_code == 404:
                raise FileNotFoundError(key)
            self._check(
                response, (206,) if byte_range else (200,)
            )  # a server that ignores Range must not be read as a slice
            async for block in response.aiter_bytes(CHUNK):
                yield block

    async def iter_range(self, key: str, start: int, end: int) -> AsyncIterator[bytes]:
        async for block in self._stream_get(key, (start, end)):
            yield block

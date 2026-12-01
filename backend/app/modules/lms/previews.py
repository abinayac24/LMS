"""Server-side PDF conversion so Office documents can be read in the browser.

Word/PowerPoint/Excel/text/CSV files are converted once to PDF by LibreOffice (headless) and the
result is cached in object storage next to the original. A file is immutable (a replacement is a
new file), so the cache never goes stale. The converted PDF is served only through the same signed
token route as every other byte (purpose ``preview``), so authorisation is unchanged. Conversion
runs in a throw-away profile with a hard timeout and at most two at a time; macros are not run in
headless conversion and the original bytes were already checked on upload.
"""

import asyncio
import shutil
import tempfile
import uuid
from pathlib import Path

from app.core.errors import AppError
from app.core.storage import ObjectStorage, tenant_key


class PreviewUnavailableError(AppError):
    status_code = 503
    code = "PREVIEW_UNAVAILABLE"
    default_message = "Document preview is not available on this server"


class PreviewFailedError(AppError):
    status_code = 422
    code = "PREVIEW_FAILED"
    default_message = "This document could not be converted for preview"


PREVIEW_EXTENSIONS = frozenset({"doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt", "csv"})
CONVERT_TIMEOUT_SECONDS = 90
_slots = asyncio.Semaphore(2)


def preview_key(tenant_id: uuid.UUID, file_id: uuid.UUID) -> str:
    return tenant_key(tenant_id, "lms", "previews", f"{file_id}.pdf")


def _soffice() -> str | None:
    return shutil.which("soffice") or shutil.which("libreoffice")


async def ensure_preview(
    storage: ObjectStorage,
    *,
    tenant_id: uuid.UUID,
    file_id: uuid.UUID,
    source_key: str,
    extension: str,
) -> None:
    key = preview_key(tenant_id, file_id)
    if await storage.exists(key):
        return
    binary = _soffice()
    if binary is None:
        raise PreviewUnavailableError()
    async with _slots:
        if await storage.exists(key):  # converted while we waited
            return
        work = Path(tempfile.mkdtemp(prefix="lms-preview-"))
        try:
            source = work / f"source.{extension}"
            source.write_bytes(await storage.get(source_key))
            proc = await asyncio.create_subprocess_exec(
                binary,
                "--headless",
                "--norestore",
                "--nolockcheck",
                f"-env:UserInstallation=file://{work / 'profile'}",
                "--convert-to",
                "pdf",
                "--outdir",
                str(work / "out"),
                str(source),
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            try:
                await asyncio.wait_for(proc.wait(), CONVERT_TIMEOUT_SECONDS)
            except TimeoutError:
                proc.kill()
                await proc.wait()
                raise PreviewFailedError("The document took too long to convert") from None
            result = work / "out" / "source.pdf"
            if proc.returncode != 0 or not result.is_file():
                raise PreviewFailedError()
            await storage.put(key, result.read_bytes(), "application/pdf")
        finally:
            shutil.rmtree(work, ignore_errors=True)

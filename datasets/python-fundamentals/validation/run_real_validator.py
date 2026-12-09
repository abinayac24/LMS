"""Drive the APPLICATION's own validation functions on a ZIP, without a database.

Mirrors the non-database steps of app.modules.lms.services.import_validation.run_validation, in the
same order, calling the real functions (no re-implementation of any rule):
  inspect_archive -> read manifest -> parse_manifest -> check_manifest -> stream_entry/put_stream
  -> _check_extracted (magic bytes for resources, UTF-8 Markdown for bodies).
NOT exercised: claim/heartbeat/revalidate/audit (all database), the import job, course creation.
"""

import asyncio
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

from app.core.config import Settings
from app.core.storage import LocalDiskStorage
from app.modules.lms.import_format import MANIFEST_NAME, check_manifest, parse_manifest
from app.modules.lms.services import import_validation as iv
from app.modules.lms.services.zip_reader import (
    ExtractionBudget,
    Issue,
    ZipLimits,
    inspect_archive,
    read_entry_bytes,
)


def issues_out(issues: list[Issue]) -> list[dict]:
    return [i.as_dict() for i in issues]


async def main(zip_path: str) -> int:
    settings = Settings()
    limits = ZipLimits.from_settings(settings)
    out: dict = {"limits": limits.__dict__.copy(), "stages": {}}
    root = Path(tempfile.mkdtemp(prefix="validate-"))
    storage = LocalDiskStorage(root)
    key = "pkg/package.zip"
    (root / "pkg").mkdir()
    shutil.copyfile(zip_path, root / key)
    size = (root / key).stat().st_size
    out["archiveBytes"] = size
    out["archiveSha256"] = hashlib.sha256((root / key).read_bytes()).hexdigest()

    try:
        inspection = await inspect_archive(storage, key, size, limits)
    except Exception as exc:  # ZipRejected
        out["stages"]["inspect_archive"] = {"ok": False, "code": getattr(exc, "code", None), "message": str(exc)}
        print(json.dumps(out, indent=2))
        return 1
    files = {e.path.casefold(): e for e in inspection.files}
    out["stages"]["inspect_archive"] = {
        "ok": not inspection.issues,
        "entries": len(inspection.entries),
        "files": len(inspection.files),
        "uncompressedBytes": inspection.total_uncompressed,
        "issues": issues_out(inspection.issues),
        "truncated": inspection.truncated,
    }
    manifest_entry = files.get(MANIFEST_NAME)
    root_ok = manifest_entry is not None and manifest_entry.path == MANIFEST_NAME
    out["stages"]["manifest_at_root"] = {"ok": root_ok}
    if inspection.issues or not root_ok:
        print(json.dumps(out, indent=2))
        return 1

    raw = await read_entry_bytes(
        storage, key, inspection, manifest_entry, limits, max_bytes=limits.max_manifest_bytes
    )
    manifest, m_issues = parse_manifest(raw)
    out["stages"]["parse_manifest"] = {"ok": manifest is not None, "issues": issues_out(m_issues)}
    if manifest is None:
        print(json.dumps(out, indent=2))
        return 1

    cross, summary = check_manifest(manifest, files, limits)
    out["stages"]["check_manifest"] = {"ok": not cross, "issues": issues_out(cross), "summary": summary}
    out["manifestSha256"] = hashlib.sha256(raw).hexdigest()
    if cross:
        print(json.dumps(out, indent=2))
        return 1

    resource_paths, body_paths = iv._roles(manifest)
    out["roles"] = {"resourceFiles": len(resource_paths), "bodyFiles": len(body_paths)}
    budget = ExtractionBudget(max_total=limits.max_total_bytes)
    # NOTE: put_stream max_bytes mirrors _extract (declared size)
    staging = iv.Staging(storage)
    failures: list[dict] = []
    extracted = 0
    for entry in inspection.files:
        dest = iv.staged_key(__import__("uuid").UUID(int=1), __import__("uuid").UUID(int=2), entry.path)
        try:
            await iv._extract(storage, key, inspection, entry, dest, limits, budget, staging)
            await iv._check_extracted(
                storage, dest, entry,
                entry.path.casefold() in resource_paths,
                entry.path.casefold() in body_paths,
            )
            extracted += 1
        except Exception as exc:  # EntryRejected
            failures.append({"path": entry.path, "code": getattr(exc, "code", type(exc).__name__), "message": str(exc)})
    out["stages"]["extract_and_content_checks"] = {
        "ok": not failures,
        "extracted": extracted,
        "total": len(inspection.files),
        "failures": failures,
        "budgetBytes": budget.total,
    }
    print(json.dumps(out, indent=2))
    shutil.rmtree(root, ignore_errors=True)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1])))

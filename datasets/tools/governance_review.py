"""Operator tool for the governance review record of an externally sourced package (stdlib only, offline).

    python datasets/tools/governance_review.py scan --package PKG.zip --review review.template.json --out review.scanned.json [--scanner clamscan]
    python datasets/tools/governance_review.py seal --package PKG.zip --review review.scanned.json --out review.json

Contract and approval rules: ``backend/app/modules/lms/services/dataset_governance.py`` (the platform's gate
decides; this tool never approves anything). Both subcommands WRITE A NEW FILE (``--out`` must not exist) and
never modify the input, the package or anything under ``datasets/``.

``scan``  runs an approved offline scanner (ClamAV's ``clamscan``) on the exact ZIP and records the result in the
          review's ``malware`` block, bound to the ZIP's SHA-256. FAIL CLOSED: when no ClamAV is installed or
          the program is not ClamAV, it exits 5, writes nothing and records nothing ("clean" is never assumed).
          The evidence is operator-attested: the platform cannot re-run the scan, it can only check that the
          evidence is complete, comes from an approved scanner name, and matches the package.
``seal``  adds ``integrity.recordSha256`` to a review whose ``review.status`` is ``approved`` (reviewer and time
          present) and whose package SHA-256 equals the ZIP. The seal detects edits made after review; it is not
          authentication (whoever can edit the file can reseal it).

Exit codes: 0 done; 2 refused (stale, not approved, unreadable input, output exists); 5 scanner unavailable.
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EXIT_OK, EXIT_REFUSED, EXIT_NO_SCANNER = 0, 2, 5
SCAN_TIMEOUT_SECONDS = 3600


class Refused(Exception):
    def __init__(self, message: str, code: int = EXIT_REFUSED) -> None:
        super().__init__(message)
        self.code = code


def seal_digest(record: dict[str, Any]) -> str:
    """Same canonical form as the backend's ``dataset_governance.seal_digest`` (cross-checked by a test)."""
    body = {k: v for k, v in record.items() if k != "integrity"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refused(f"cannot read {path.name}: {type(exc).__name__}") from exc
    if not isinstance(data, dict):
        raise Refused(f"{path.name} must contain a JSON object")
    return data


def _write_new(path: Path, record: dict[str, Any]) -> None:
    if path.exists():
        raise Refused(f"{path} already exists; nothing is overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(record, indent=2, ensure_ascii=False) + "\n")


def _bound(record: dict[str, Any], package: Path) -> str:
    sha = sha256_file(package)
    bound = record.get("package", {}).get("sha256") if isinstance(record.get("package"), dict) else None
    if bound != sha:
        raise Refused("the review is bound to a different package (SHA-256 differs): it is stale for this ZIP")
    return sha


def seal(review: Path, package: Path, out: Path) -> dict[str, Any]:
    record = _load(review)
    _bound(record, package)
    verdict = record.get("review")
    if not isinstance(verdict, dict) or verdict.get("status") != "approved" or not verdict.get("reviewer") or not verdict.get("reviewedAt"):
        raise Refused("only a review with status 'approved', a reviewer and a review time can be sealed")
    record["integrity"] = {"recordSha256": seal_digest(record)}
    _write_new(out, record)
    return record


_INFECTED = re.compile(r"Infected files:\s*(\d+)")
_SCANNED = re.compile(r"Scanned files:\s*(\d+)")


def scan(review: Path, package: Path, out: Path, scanner: str = "clamscan") -> dict[str, Any]:
    record = _load(review)
    sha = _bound(record, package)
    exe = shutil.which(scanner)
    if exe is None:
        raise Refused("SCANNER_UNAVAILABLE: no ClamAV scanner is installed here; nothing was recorded and the package cannot be approved", EXIT_NO_SCANNER)
    try:
        version_run = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refused(f"SCANNER_UNAVAILABLE: the scanner could not be started ({type(exc).__name__})", EXIT_NO_SCANNER) from exc
    banner = (version_run.stdout or "").strip().splitlines()[0] if (version_run.stdout or "").strip() else ""
    if version_run.returncode != 0 or not banner.startswith("ClamAV "):
        raise Refused("SCANNER_UNAVAILABLE: the program is not ClamAV; refusing to record its output as a malware scan", EXIT_NO_SCANNER)
    version = banner.split()[1].split("/")[0]
    started = datetime.now(timezone.utc)
    try:
        run = subprocess.run([exe, "--infected", "--stdout", str(package)], capture_output=True, text=True, timeout=SCAN_TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        run = None
    block: dict[str, Any] = {"scanner": {"name": "ClamAV", "version": version}, "scannedAt": started.isoformat().replace("+00:00", "Z"), "packageSha256": sha}
    infected = _INFECTED.search(run.stdout) if run else None
    scanned = _SCANNED.search(run.stdout) if run else None
    if run is None or run.returncode not in (0, 1) or infected is None or scanned is None:
        block.update(status="failed", infectedCount=None, filesScanned=None)
    elif run.returncode == 1 or int(infected.group(1)) > 0:
        block.update(status="infected", infectedCount=int(infected.group(1)), filesScanned=int(scanned.group(1)))
    else:
        block.update(status="clean" if int(scanned.group(1)) >= 1 else "failed", infectedCount=0, filesScanned=int(scanned.group(1)))
    record["malware"] = block
    record.pop("integrity", None)  # the record changed: any earlier seal is void
    _write_new(out, record)
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="governance_review", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "seal"):
        p = sub.add_parser(name)
        p.add_argument("--package", type=Path, required=True)
        p.add_argument("--review", type=Path, required=True)
        p.add_argument("--out", type=Path, required=True)
        if name == "scan":
            p.add_argument("--scanner", default="clamscan", help="the ClamAV scanner executable (default: clamscan on PATH)")
    args = parser.parse_args(argv)
    try:
        if not args.package.is_file():
            raise Refused(f"{args.package} does not exist")
        if args.command == "seal":
            seal(args.review, args.package, args.out)
        else:
            record = scan(args.review, args.package, args.out, args.scanner)
            print(f"malware scan recorded as: {record['malware']['status']}")
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return exc.code
    print(f"wrote {args.out}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

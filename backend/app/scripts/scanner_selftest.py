"""Operational self-test of the malware scanner path (writes nothing to any database).

    docker compose exec backend python -m app.scripts.scanner_selftest

Builds two tiny archives in a throw-away temp directory: one clean, one carrying the standard EICAR antivirus
test string (harmless; it is assembled from two parts in memory and is never stored in the repository). Both are
scanned through the SAME code the platform ``/scan`` route uses and with the configured scanner. Exit code 0 only
when the clean archive is ``clean`` AND the EICAR archive is ``infected``. Any other outcome (scanner
unreachable, wrong answer) exits 1, which is the fail-closed expectation: investigate before approving anything.
"""

import asyncio
import json
import sys
import tempfile
import zipfile
from pathlib import Path

from app.core.config import get_settings
from app.modules.lms.services import malware_scanner as scanner


def _eicar() -> bytes:
    # two halves, so this file itself is not flagged by an on-access scanner
    head = "X5O!P%@AP[4" + chr(92) + "PZX54(P^)7CC)7}$"
    return (head + "EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*").encode("ascii")


def _zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return path


async def main() -> int:
    settings = get_settings()
    print(f"scanner mode: {settings.malware_scanner}")
    with tempfile.TemporaryDirectory(prefix="scanner-selftest-") as tmp:
        root = Path(tmp)
        clean = _zip(root / "clean.zip", {"manifest.json": b"{}", "lesson.md": b"# plain text\n"})
        eicar = _zip(root / "eicar.zip", {"manifest.json": b"{}", "files/test.txt": _eicar()})
        ok = True
        for label, path, expected in (("clean", clean, "clean"), ("eicar", eicar, "infected")):
            result = await scanner.scan_package(path, settings)
            good = result.status == expected
            ok = ok and good
            print(
                f"{'PASS' if good else 'FAIL'} {label}: status={result.status} (expected {expected}) "
                f"scanner={result.scanner_name} version={result.scanner_version} "
                f"files={result.files_scanned} evidence={json.dumps(result.evidence)[:300]}"
            )
    print("SELFTEST OK" if ok else "SELFTEST FAILED: do not approve any package until this passes")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

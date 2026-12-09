"""Operational health check of the malware scanner as THIS container sees it (writes nothing anywhere).

    docker compose exec backend python -m app.scripts.check_scanner_health [--max-age-hours 72] [--skip-selftest]
    docker compose exec worker  python -m app.scripts.check_scanner_health

Run it in BOTH backend and worker: each reads its own scanner settings, so a mismatch shows up as a failure.
Checks, in order: (1) the daemon answers; (2) the signature version and date it REPORTS (the loaded database,
never freshclam's download log); (3) that date is not older than the threshold; (4) the clean/EICAR self-test.
Exit codes: 0 healthy; 1 scanner unavailable or not ClamAV; 2 definitions stale or date unreadable;
3 self-test failed; 4 scanner mode is not clamd (nothing to monitor). Any non-zero is a fail-closed condition:
imports must not be approved until it is investigated. The threshold is an operator choice (default 72 h).
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from app.core.config import get_settings
from app.modules.lms.services import malware_scanner as scanner
from app.scripts import scanner_selftest


def parse_definition_date(text: str | None) -> datetime | None:
    """ClamAV prints e.g. ``Mon Dec  7 06:25:44 2026`` (UTC). None when it cannot be read."""
    if not text:
        return None
    try:
        return datetime.strptime(" ".join(text.split()), "%a %b %d %H:%M:%S %Y").replace(tzinfo=UTC)
    except ValueError:
        return None


async def main(max_age_hours: float, skip_selftest: bool) -> int:
    settings = get_settings()
    print(f"scanner mode: {settings.malware_scanner}")
    if settings.malware_scanner != "clamd":
        print("NOT MONITORABLE: MALWARE_SCANNER is not 'clamd' in this container")
        return 4
    host, port = settings.malware_clamd_host, int(settings.malware_clamd_port)
    try:
        banner = await scanner._clamd_command(host, port, b"zVERSION\0", None, 15)
    except (OSError, TimeoutError, asyncio.IncompleteReadError) as exc:
        print(f"UNAVAILABLE: no answer from {host}:{port} ({type(exc).__name__})")
        return 1
    m = scanner._CLAMD_VERSION.match(banner.strip())
    if m is None:
        print(f"UNAVAILABLE: {host}:{port} did not identify itself as ClamAV")
        return 1
    stamp = parse_definition_date(m.group(3))
    print(f"daemon {host}:{port} reports: {banner.strip()}")
    if stamp is None:
        print("STALE?: the reported definition date could not be read; treat as failing")
        return 2
    age = (datetime.now(UTC) - stamp).total_seconds() / 3600
    print(f"loaded definitions {m.group(2)} dated {stamp.isoformat()} ({age:.1f} h old; threshold {max_age_hours:g} h)")
    if age > max_age_hours:
        print("STALE: the daemon is running older definitions than the threshold allows")
        return 2
    if not skip_selftest and await scanner_selftest.main() != 0:
        return 3
    print("SCANNER HEALTHY")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-age-hours", type=float, default=72.0)
    ap.add_argument("--skip-selftest", action="store_true")
    ns = ap.parse_args()
    sys.exit(asyncio.run(main(ns.max_age_hours, ns.skip_selftest)))

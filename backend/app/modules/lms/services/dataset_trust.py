"""Reads the trusted governance store (source registry, reviewer decisions, server scan records).

The catalogue lives on a folder that dataset writers can edit; the verdict about a package must not.
Those facts live in three append-only, platform-written tables (migration 0022, see
``dataset_governance.Authority``). This module only READS them, for the catalogue and for the import
worker's last-moment re-check. Writers are the platform routes in ``app.modules.platform.governance``.

* Nothing is cached: every catalogue build reads the newest rows, so a revocation takes effect on the
  next request (and the worker re-checks right before it imports).
* A missing table (migration not applied) means "nothing registered, nothing approved": native packages
  are unaffected, external ones stay pending. Any other failure reading the store is reported as
  ``available=False`` and the catalogue then offers NOTHING (fail closed).
* The connection is a short-lived NullPool engine, so it is safe from any event loop (API, worker, tests).
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.core.logging import get_logger
from app.modules.lms.services.dataset_governance import Authority

logger = get_logger(__name__)

_ENGINES: dict[str, AsyncEngine] = {}
_OVERRIDE: list[Trust] = []


def _iso(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value


@dataclass(frozen=True)
class Trust:
    registrations: dict[str, dict[str, Any]] = field(default_factory=dict)  # EXTERNAL sources, one per key
    native_pins: dict[str, frozenset[str]] = field(default_factory=dict)  # key -> pinned package digests
    decisions: dict[str, dict[str, Any]] = field(default_factory=dict)  # newest per key
    scans: dict[tuple[str, str], dict[str, Any]] = field(
        default_factory=dict
    )  # newest per (key, sha)
    strict: bool = False
    available: bool = True

    def authority_for(self, key: str, sha256: str | None) -> Authority:
        return Authority(
            registration=self.registrations.get(key),
            native_pins=self.native_pins.get(key, frozenset()),
            decision=self.decisions.get(key),
            scan=self.scans.get((key, sha256 or "")),
            strict=self.strict,
            available=self.available,
        )


UNAVAILABLE = Trust(available=False)


def import_allowed(trust: Trust, key: str, sha256: str) -> bool:
    """Folder-independent gate used by the worker: may this exact package be imported right now?"""
    if not trust.available:
        return False
    reg = trust.registrations.get(key)
    if not reg or reg.get("classification") != "external":
        return True  # nothing registered: native, or governed by the markers at catalogue time
    d = trust.decisions.get(key)
    return bool(d and d.get("decision") == "approved" and d.get("packageSha256") == sha256)


@contextlib.contextmanager
def override(trust: Trust) -> Iterator[None]:
    """Tests only: use ``trust`` instead of reading the database."""
    _OVERRIDE.append(trust)
    try:
        yield
    finally:
        _OVERRIDE.pop()


def _engine(settings: Settings) -> AsyncEngine:
    url = settings.database_url.get_secret_value()
    eng = _ENGINES.get(url)
    if eng is None:
        eng = create_async_engine(url, poolclass=NullPool)
        _ENGINES[url] = eng
    return eng


def _registration(r: Any) -> dict[str, Any]:
    return {
        "classification": r.classification,
        "sourceType": r.source_type,
        "sourceReference": r.source_reference,
        "packageSha256": r.package_sha256,
        "reason": r.reason,
        "registeredBy": str(r.registered_by),
        "registeredAt": _iso(r.registered_at),
    }


def _decision(r: Any) -> dict[str, Any]:
    return {
        "id": str(r.id),
        "decision": r.decision,
        "packageSha256": r.package_sha256,
        "reviewSha256": r.review_sha256,
        "reason": r.reason,
        "scanRecordId": str(r.scan_record_id) if r.scan_record_id else None,
        "reviewerId": str(r.reviewer_id),
        "reviewerEmail": r.reviewer_email,
        "decidedAt": _iso(r.decided_at),
    }


def _scan(r: Any) -> dict[str, Any]:
    return {
        "id": str(r.id),
        "status": r.status,
        "packageSha256": r.package_sha256,
        "scannerName": r.scanner_name,
        "scannerVersion": r.scanner_version,
        "filesScanned": r.files_scanned,
        "infectedCount": r.infected_count,
        "evidence": r.evidence if isinstance(r.evidence, dict) else {},
        "scannedAt": _iso(r.scanned_at),
        "scannedAtDt": r.scanned_at,
    }


async def load(settings: Settings) -> Trust:
    """The current trusted facts. Never raises: a failure becomes ``available=False``."""
    if _OVERRIDE:
        return _OVERRIDE[-1]
    strict = bool(getattr(settings, "dataset_classification_strict", False))
    try:
        async with _engine(settings).connect() as conn:
            regs = (
                await conn.execute(text("SELECT * FROM dataset_source_registrations"))
            ).fetchall()
            decs = (
                await conn.execute(
                    text(
                        "SELECT DISTINCT ON (dataset_key) * FROM dataset_review_decisions "
                        "ORDER BY dataset_key, seq DESC"
                    )
                )
            ).fetchall()
            scans = (
                await conn.execute(
                    text(
                        "SELECT DISTINCT ON (dataset_key, package_sha256) * FROM dataset_scan_records "
                        "ORDER BY dataset_key, package_sha256, seq DESC"
                    )
                )
            ).fetchall()
    except ProgrammingError as exc:
        if "does not exist" in str(
            exc
        ):  # migration 0022 not applied: nothing registered, nothing approved
            return Trust(strict=strict)
        logger.warning("dataset_trust_unavailable", error=type(exc).__name__)
        return UNAVAILABLE
    except Exception as exc:  # noqa: BLE001 - fail closed, never raise into the catalogue
        logger.warning("dataset_trust_unavailable", error=type(exc).__name__)
        return UNAVAILABLE
    pins: dict[str, set[str]] = {}
    for r in regs:
        if r.classification == "native" and r.package_sha256:
            pins.setdefault(r.dataset_key, set()).add(r.package_sha256)
    return Trust(
        registrations={r.dataset_key: _registration(r) for r in regs if r.classification == "external"},
        native_pins={k: frozenset(v) for k, v in pins.items()},
        decisions={r.dataset_key: _decision(r) for r in decs},
        scans={(r.dataset_key, r.package_sha256): _scan(r) for r in scans},
        strict=strict,
    )

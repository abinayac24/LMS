"""Governance gate for externally sourced course packages (policy ``2026-12-governance-1``).

One source-independent contract. A package that does NOT come from the platform's own authors (a Moodle
conversion today; any future adapter) may only enter the shared catalogue's import-ready set when a
separate review record, ``review.json`` beside its ``dist/`` folder, proves that people looked at it::

    <key>/dist/<name>.zip
    <key>/review.json          the review record (this module validates it; it never writes it)

Nothing here touches a database, a tenant, the network or the package bytes: the validator is a pure
function of (package SHA-256, the package's own ``extensions`` block, the parsed review record), so the
catalogue can call it on every scan and tests can call it with plain dictionaries.

FAIL CLOSED. A package is *external* (governance required) when ANY of these hold: ``catalog.json``
declares a ``source``; ``review.json`` exists; or the package carries an ``extensions.agnohireIngestion``
block (what the offline converter writes). Only a package with none of them is native and exempt, which
keeps PYF-101, JAV-101 and C-101 exactly as they were. This protects against accidents and unreviewed
converter output; it cannot stop an operator with write access to ``datasets/`` who strips every marker
(that person can equally replace any native package), so the folder's write access is part of the trust
boundary.

Approval needs ALL of these gates (each reports ``approved | pending | blocked``):

* ``rights``      source type + reference, rights holder, licence, written grant reference, grant scope in
                  the allowed set, and ``rights.status == "approved"``. Nothing is inferred.
* ``malware``     ``malware.status == "clean"`` with evidence: a scanner on the approved list, its version,
                  a scan timestamp (not in the future), ``infectedCount == 0`` and ``packageSha256`` equal
                  to the package. File-type and magic-byte checks are NOT a scan and count for nothing.
* ``privacy``     the e-mail policy version/choice recorded (an opt-out needs a written justification),
                  every finding the package carries (phone numbers and identifiers flagged for review)
                  resolved by a person, and ``privacy.status == "approved"``. A package with no findings
                  still needs that human confirmation: absence of findings is never proof of absence.
* ``unsupported`` every unsupported item of the package has a reviewer disposition. ``accepted_limitation``
                  (needs a note) approves; ``pending`` leaves the gate pending; ``remediation_required`` and
                  ``rejected`` block. ``converted`` is not a disposition: a reviewer cannot declare content
                  converted that was not.
* ``completeness`` a conversion the package itself marks incomplete needs ``conversion.acknowledgedIncomplete``.
* ``integrity``   ``package.sha256`` equals the package's real SHA-256, so any change to the ZIP makes the
                  previous review stale, and an approved record carries a matching ``integrity.recordSha256``
                  seal (see :func:`seal_digest`), so a hand-edit after review is detected.

The seal is an integrity check, NOT authentication: whoever can edit the file can recompute it, and the
reviewer name is free text. Real reviewer authentication needs the (unapproved, D8) database provenance
work or signing. The Python and the tooling version of ``seal_digest`` must agree (tested).

The overall status is ``not_required`` (native), ``approved``, ``pending``, ``blocked``, ``stale``
(review bound to a different package) or ``invalid`` (malformed, tampered, contradictory).
"""

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

GOVERNANCE_VERSION = "2026-12-governance-1"
SCHEMA_VERSION = 1
REVIEW_FILE = "review.json"
MAX_REVIEW_BYTES = 512 * 1024
INGESTION_KEY = "agnohireIngestion"

#: Scanners the platform accepts as evidence. ClamAV is the architecture recommendation; the owner approved
#: "an approved offline scanner" without naming one, so confirming or extending this list is an owner
#: decision (a code change on purpose).
APPROVED_SCANNERS = frozenset({"clamav"})
GRANT_SCOPES = frozenset({"all-institutions", "named-institutions", "internal-only"})
EMAIL_POLICIES = frozenset({"redact", "keep"})

GATES = ("rights", "malware", "privacy", "unsupported", "completeness", "integrity")
#: gates added by the trusted authority layer (:class:`Authority`): server-recorded scan + authenticated decision
AUTHORITY_GATES = ("scan", "approval")
STATUS_NOT_REQUIRED, STATUS_APPROVED, STATUS_PENDING = "not_required", "approved", "pending"
STATUS_BLOCKED, STATUS_STALE, STATUS_INVALID = "blocked", "stale", "invalid"
STATUS_REVOKED = "revoked"

UNSUPPORTED_DISPOSITIONS = frozenset(
    {"pending", "accepted_limitation", "remediation_required", "rejected"}
)
FINDING_DISPOSITIONS = frozenset(
    {"pending", "accepted", "false_positive", "remediation_required", "rejected"}
)
_RESOLVED_FINDING = frozenset({"accepted", "false_positive"})

_SHA = re.compile(r"^[0-9a-f]{64}$")
_TOKEN = re.compile(r"^[a-z][a-z0-9_-]{1,39}$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")
MAX_ITEMS = 5000
_FUTURE_SLACK = timedelta(minutes=5)


@dataclass(frozen=True)
class GovernanceError:
    code: str
    gate: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "gate": self.gate, "message": self.message}


@dataclass(frozen=True)
class Governance:
    required: bool
    status: str
    gates: dict[str, str] = field(default_factory=dict)
    errors: tuple[GovernanceError, ...] = ()
    summary: dict[str, Any] = field(default_factory=dict)

    @property
    def approved(self) -> bool:
        return not self.required or self.status == STATUS_APPROVED

    def problem_codes(self) -> tuple[str, ...]:
        """Catalogue problem codes: empty when the package may be imported."""
        if self.approved:
            return ()
        if self.summary.get("trustAvailable") is False:
            return ("GOVERNANCE_TRUST_UNAVAILABLE",)
        if self.summary.get("unclassified"):
            return ("GOVERNANCE_UNCLASSIFIED",)
        if self.status == STATUS_REVOKED:
            return ("GOVERNANCE_REVOKED",)
        if self.status == STATUS_INVALID:
            return ("GOVERNANCE_REVIEW_INVALID",)
        if self.status == STATUS_STALE:
            return ("GOVERNANCE_REVIEW_STALE",)
        if not self.summary.get("reviewPresent"):
            return ("GOVERNANCE_REVIEW_MISSING",)
        codes = [
            f"GOVERNANCE_{gate.upper()}"
            for gate, state in self.gates.items()
            if state != STATUS_APPROVED and gate != "integrity"
        ]
        return tuple(codes) or ("GOVERNANCE_NOT_APPROVED",)

    def as_dict(self) -> dict[str, Any]:
        return {
            "required": self.required,
            "status": self.status,
            "approved": self.approved,
            "version": GOVERNANCE_VERSION,
            "gates": dict(self.gates),
            "errors": [e.as_dict() for e in self.errors],
            **self.summary,
        }


NOT_REQUIRED = Governance(
    required=False, status=STATUS_NOT_REQUIRED, summary={"reviewPresent": False}
)


# ----------------------------------------------------------------------------- helpers
def seal_digest(record: Mapping[str, Any]) -> str:
    """SHA-256 of the canonical JSON of the record WITHOUT its ``integrity`` block."""
    body = {k: v for k, v in record.items() if k != "integrity"}
    text = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_review(root: Path) -> tuple[bool, Any]:
    """``(present, parsed)``. ``parsed`` is the decoded JSON, or ``None`` when unreadable/oversized/not JSON
    (callers treat a present-but-None review as invalid, never as absent)."""
    path = root / REVIEW_FILE
    try:
        if not path.exists():
            return False, None
        if path.stat().st_size > MAX_REVIEW_BYTES:
            return True, None
        return True, json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True, None


def _text(value: Any, limit: int = 300) -> str | None:
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


def _when(value: Any, now: datetime) -> tuple[datetime | None, str | None]:
    """Parse an ISO-8601 instant; returns (value, problem)."""
    if not isinstance(value, str) or not value.strip():
        return None, "missing"
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None, "not an ISO-8601 time"
    if parsed.tzinfo is None:
        return None, "has no time zone"
    if parsed > now + _FUTURE_SLACK:
        return None, "is in the future"
    return parsed, None


class _Run:
    """Collects errors and gate states for one evaluation."""

    def __init__(self) -> None:
        self.errors: list[GovernanceError] = []
        self.gates: dict[str, str] = {
            g: STATUS_APPROVED for g in GATES
        }  # states only ever escalate
        self.structural = False

    def err(self, gate: str, code: str, message: str, *, structural: bool = False) -> None:
        if len(self.errors) < 200:
            self.errors.append(GovernanceError(code, gate, message))
        if structural:
            self.structural = True

    def set(self, gate: str, state: str) -> None:
        order = {STATUS_APPROVED: 0, STATUS_PENDING: 1, STATUS_BLOCKED: 2}
        if order[state] > order[self.gates[gate]]:
            self.gates[gate] = state


def is_external(
    *,
    declared_source: Mapping[str, Any] | None,
    extensions: Mapping[str, Any] | None,
    review_present: bool,
) -> bool:
    return (
        bool(declared_source) or review_present or bool(extensions and INGESTION_KEY in extensions)
    )


# ----------------------------------------------------------------------------- the gates
def _rights(run: _Run, review: Mapping[str, Any]) -> dict[str, Any]:
    src = review.get("source")
    rights = review.get("rights")
    summary: dict[str, Any] = {}
    state = STATUS_APPROVED
    if (
        not isinstance(src, dict)
        or not _TOKEN.match(str(src.get("type", "")))
        or not _text(src.get("reference"))
    ):
        run.err(
            "rights",
            "SOURCE_MISSING",
            "The source type and original source reference are missing or malformed.",
        )
        state = STATUS_BLOCKED
        summary_source = None
    else:
        summary_source = {"type": src["type"], "reference": _text(src["reference"])}
    if not isinstance(rights, dict):
        run.err("rights", "RIGHTS_MISSING", "The rights section is missing.")
        run.set("rights", STATUS_PENDING if state != STATUS_BLOCKED else STATUS_BLOCKED)
        return {"source": summary_source, "rights": None}
    declared = rights.get("status")
    if declared not in ("pending", "approved", "rejected"):
        run.err(
            "rights",
            "RIGHTS_STATUS_INVALID",
            "rights.status must be pending, approved or rejected.",
            structural=True,
        )
        declared = "pending"
    missing: list[str] = []
    for name, code in (
        ("rightsHolder", "RIGHTS_HOLDER_MISSING"),
        ("licence", "LICENCE_MISSING"),
        ("grantReference", "GRANT_REFERENCE_MISSING"),
    ):
        if not _text(rights.get(name)):
            run.err("rights", code, f"rights.{name} is missing.")
            missing.append(name)
    scope = rights.get("grantScope")
    if scope not in GRANT_SCOPES:
        run.err(
            "rights",
            "GRANT_SCOPE_INVALID",
            f"rights.grantScope must be one of {sorted(GRANT_SCOPES)}.",
        )
        missing.append("grantScope")
    url = _text(rights.get("licenceUrl"), 500)
    if url is not None and not url.startswith("https://"):
        run.err("rights", "LICENCE_URL_INVALID", "rights.licenceUrl must be an https:// address.")
        missing.append("licenceUrl")
    if declared == "rejected":
        state = STATUS_BLOCKED
    elif declared == "pending":
        state = STATUS_PENDING if state != STATUS_BLOCKED else STATUS_BLOCKED
    elif missing or state == STATUS_BLOCKED:
        run.err(
            "rights",
            "RIGHTS_APPROVED_WITHOUT_EVIDENCE",
            "Rights are marked approved but required evidence is missing; approval is not accepted.",
        )
        state = STATUS_BLOCKED
    run.set("rights", state)
    summary.update(
        {
            "source": summary_source,
            "rights": {
                "status": declared
                if state != STATUS_BLOCKED or declared != "approved"
                else "blocked",  # approval without evidence reads blocked
                "rightsHolder": _text(rights.get("rightsHolder")),
                "licence": _text(rights.get("licence")),
                "licenceUrl": url,
                "grantReference": _text(rights.get("grantReference")),
                "grantScope": scope if scope in GRANT_SCOPES else None,
            },
        }
    )
    return summary


def _malware(
    run: _Run, review: Mapping[str, Any], package_sha: str | None, now: datetime
) -> dict[str, Any]:
    scan = review.get("malware")
    if not isinstance(scan, dict):
        run.err(
            "malware",
            "SCAN_MISSING",
            "There is no malware scan evidence. File-type checks are not a malware scan.",
        )
        run.set("malware", STATUS_PENDING)
        return {"malware": {"status": "missing"}}
    declared = scan.get("status")
    if declared not in ("pending", "clean", "infected", "failed"):
        run.err(
            "malware",
            "SCAN_STATUS_INVALID",
            "malware.status must be pending, clean, infected or failed.",
            structural=True,
        )
        declared = "pending"
    scanner: dict[str, Any] = _as_dict(scan.get("scanner"))
    name = (_text(scanner.get("name"), 80) or "").lower()
    summary = {
        "malware": {
            "status": declared,
            "scanner": _text(scanner.get("name"), 80),
            "scannerVersion": _text(scanner.get("version"), 80),
            "scannedAt": _text(scan.get("scannedAt"), 40),
        }
    }
    if declared == "infected":
        run.err("malware", "SCAN_INFECTED", "The scan reported infected content.")
        run.set("malware", STATUS_BLOCKED)
        return summary
    if declared == "failed":
        run.err("malware", "SCAN_FAILED", "The scan did not complete.")
        run.set("malware", STATUS_BLOCKED)
        return summary
    if declared == "pending":
        run.err("malware", "SCAN_PENDING", "The malware scan has not been run.")
        run.set("malware", STATUS_PENDING)
        return summary
    problems: list[str] = []
    if name not in APPROVED_SCANNERS:
        problems.append(
            f"scanner {name or '(none)'!r} is not on the approved list {sorted(APPROVED_SCANNERS)}"
        )
    if not _text(scanner.get("version"), 80):
        problems.append("scanner version is missing")
    when, why = _when(scan.get("scannedAt"), now)
    if when is None:
        problems.append(f"scannedAt {why}")
    if scan.get("infectedCount") != 0 or isinstance(scan.get("infectedCount"), bool):
        problems.append("infectedCount must be exactly 0")
    scanned = scan.get("filesScanned")
    if not isinstance(scanned, int) or isinstance(scanned, bool) or scanned < 1:
        problems.append("filesScanned must be at least 1")
    if not isinstance(scan.get("packageSha256"), str) or scan.get("packageSha256") != package_sha:
        problems.append("the scan evidence is not bound to this package's SHA-256")
    if problems:
        for p in problems:
            run.err("malware", "SCAN_EVIDENCE_INVALID", f"Scan evidence rejected: {p}.")
        run.set("malware", STATUS_BLOCKED)
        summary["malware"]["status"] = "invalid"
        return summary
    run.set("malware", STATUS_APPROVED)
    return summary


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _privacy(run: _Run, review: Mapping[str, Any], ingestion: Mapping[str, Any]) -> dict[str, Any]:
    priv_raw = review.get("privacy")
    package_priv: dict[str, Any] = _as_dict(ingestion.get("privacy"))
    package_findings = [
        f
        for f in (package_priv.get("identifierFindings") or [])
        if isinstance(f, dict) and f.get("id")
    ]
    if not isinstance(priv_raw, dict):
        run.err("privacy", "PRIVACY_MISSING", "The privacy section is missing.")
        run.set("privacy", STATUS_PENDING)
        return {
            "privacy": {
                "status": "missing",
                "findings": len(package_findings),
                "unresolved": len(package_findings),
            }
        }
    priv: dict[str, Any] = priv_raw
    state = STATUS_APPROVED
    flagged_total = package_priv.get("identifiersFlagged")
    if isinstance(flagged_total, int) and flagged_total > len(package_findings):
        # the converter counted more possible identifiers than it listed: they cannot all be reviewed one by one
        run.err(
            "privacy",
            "FINDINGS_TRUNCATED",
            f"The conversion flagged {flagged_total} possible identifiers but lists only {len(package_findings)}; re-convert after reducing the source text.",
        )
        state = STATUS_BLOCKED
    policy = priv.get("emailPolicy")
    if policy not in EMAIL_POLICIES:
        run.err("privacy", "EMAIL_POLICY_INVALID", "privacy.emailPolicy must be redact or keep.")
        state = STATUS_BLOCKED
    opt_out = priv.get("emailOptOut")
    if not isinstance(opt_out, bool) or (
        policy in EMAIL_POLICIES and opt_out != (policy == "keep")
    ):
        run.err(
            "privacy",
            "EMAIL_OPT_OUT_INCONSISTENT",
            "privacy.emailOptOut must be recorded and equal (emailPolicy == 'keep').",
            structural=True,
        )
        state = STATUS_BLOCKED
    package_policy = package_priv.get("emailPolicy")
    if package_policy and policy and package_policy != policy:
        run.err(
            "privacy",
            "EMAIL_POLICY_MISMATCH",
            "The review's e-mail policy differs from the one the conversion applied.",
            structural=True,
        )
        state = STATUS_BLOCKED
    if not _text(priv.get("policyVersion"), 60):
        run.err("privacy", "POLICY_VERSION_MISSING", "privacy.policyVersion is missing.")
        state = STATUS_BLOCKED
    elif (
        package_priv.get("policyVersion") and priv["policyVersion"] != package_priv["policyVersion"]
    ):
        run.err(
            "privacy",
            "POLICY_VERSION_MISMATCH",
            "The review's privacy policy version differs from the conversion's.",
            structural=True,
        )
        state = STATUS_BLOCKED
    if opt_out is True and not _text(priv.get("optOutJustification"), 500):
        run.err(
            "privacy",
            "OPT_OUT_UNJUSTIFIED",
            "E-mail redaction was switched off; a written justification is required.",
        )
        state = STATUS_BLOCKED

    reviewed = priv.get("findings", [])
    if not isinstance(reviewed, list) or len(reviewed) > MAX_ITEMS:
        run.err(
            "privacy", "FINDINGS_MALFORMED", "privacy.findings must be a list.", structural=True
        )
        reviewed = []
    by_id: dict[str, dict[str, Any]] = {}
    for item in reviewed:
        fid = item.get("id") if isinstance(item, dict) else None
        if not isinstance(fid, str) or not _ID.match(fid):
            run.err(
                "privacy",
                "FINDING_ID_INVALID",
                "A privacy finding has no valid id.",
                structural=True,
            )
        elif fid in by_id:
            run.err(
                "privacy",
                "FINDING_DUPLICATE",
                f"Privacy finding {fid} is listed twice.",
                structural=True,
            )
        else:
            by_id[fid] = item
    pending = 0
    for fid, item in by_id.items():
        disp = item.get("disposition")
        if disp not in FINDING_DISPOSITIONS:
            run.err(
                "privacy",
                "FINDING_DISPOSITION_INVALID",
                f"Privacy finding {fid} has an invalid disposition.",
                structural=True,
            )
            state = STATUS_BLOCKED
        elif disp == "pending":
            pending += 1
            if state != STATUS_BLOCKED:
                state = STATUS_PENDING
        elif disp not in _RESOLVED_FINDING:
            run.err("privacy", "FINDING_BLOCKING", f"Privacy finding {fid} is marked {disp}.")
            state = STATUS_BLOCKED
        elif disp == "accepted" and not _text(item.get("note")):
            run.err(
                "privacy",
                "FINDING_NOTE_MISSING",
                f"Privacy finding {fid} is accepted without a note.",
            )
            state = STATUS_BLOCKED
        if fid not in {str(f["id"]) for f in package_findings} and not fid.startswith("R"):
            run.err(
                "privacy",
                "FINDING_UNKNOWN",
                f"Finding {fid} does not exist in the package (reviewer-added ids start with R).",
                structural=True,
            )
    for f in package_findings:
        fid = str(f["id"])
        if fid not in by_id:
            pending += 1
            run.err(
                "privacy",
                "FINDING_UNREVIEWED",
                f"Privacy finding {fid} ({f.get('kind', 'identifier')}) has no review entry.",
            )
            if state != STATUS_BLOCKED:
                state = STATUS_PENDING
    declared = priv.get("status")
    if declared not in ("pending", "approved"):
        run.err(
            "privacy",
            "PRIVACY_STATUS_INVALID",
            "privacy.status must be pending or approved.",
            structural=True,
        )
        declared = "pending"
    if declared != "approved" and state == STATUS_APPROVED:
        run.err(
            "privacy",
            "PRIVACY_NOT_CONFIRMED",
            "A person has not confirmed the privacy review (no findings is not proof of no personal data).",
        )
        state = STATUS_PENDING
    run.set("privacy", state)
    return {
        "privacy": {
            "status": declared,
            "policyVersion": _text(priv.get("policyVersion"), 60),
            "emailPolicy": policy if policy in EMAIL_POLICIES else None,
            "emailOptOut": opt_out if isinstance(opt_out, bool) else None,
            "findings": len(package_findings) + len([i for i in by_id if i.startswith("R")]),
            "unresolved": pending,
        }
    }


def _unsupported(
    run: _Run, review: Mapping[str, Any], ingestion: Mapping[str, Any]
) -> dict[str, Any]:
    package_items = [
        u for u in (ingestion.get("unsupported") or []) if isinstance(u, dict) and u.get("id")
    ]
    package_ids = {str(u["id"]) for u in package_items}
    reviewed = review.get("unsupported", [])
    if not isinstance(reviewed, list) or len(reviewed) > MAX_ITEMS:
        run.err(
            "unsupported", "UNSUPPORTED_MALFORMED", "unsupported must be a list.", structural=True
        )
        reviewed = []
    by_id: dict[str, dict[str, Any]] = {}
    for item in reviewed:
        uid = item.get("id") if isinstance(item, dict) else None
        if not isinstance(uid, str) or not _ID.match(uid):
            run.err(
                "unsupported",
                "UNSUPPORTED_ID_INVALID",
                "A reviewed item has no valid id.",
                structural=True,
            )
        elif uid in by_id:
            run.err(
                "unsupported",
                "UNSUPPORTED_DUPLICATE",
                f"Item {uid} is listed twice.",
                structural=True,
            )
        else:
            by_id[uid] = item
    state = STATUS_APPROVED
    pending = blocking = accepted = 0
    for uid, item in by_id.items():
        disp = item.get("disposition")
        if disp == "converted" or str(item.get("status", "")).lower() == "converted":
            run.err(
                "unsupported",
                "DISPOSITION_CONVERTED",
                f"Item {uid} cannot be marked converted: it was not converted. Use accepted_limitation, remediation_required or rejected.",
                structural=True,
            )
        elif disp not in UNSUPPORTED_DISPOSITIONS:
            run.err(
                "unsupported",
                "DISPOSITION_INVALID",
                f"Item {uid} has an invalid disposition.",
                structural=True,
            )
        elif uid not in package_ids:
            run.err(
                "unsupported",
                "UNSUPPORTED_UNKNOWN",
                f"Item {uid} is not an unsupported item of this package.",
                structural=True,
            )
        elif disp == "pending":
            pending += 1
        elif disp == "accepted_limitation":
            if _text(item.get("note")):
                accepted += 1
            else:
                blocking += 1
                run.err(
                    "unsupported",
                    "LIMITATION_NOTE_MISSING",
                    f"Item {uid} is accepted as a limitation without a note.",
                )
        else:
            blocking += 1
            run.err("unsupported", "ITEM_BLOCKING", f"Item {uid} is marked {disp}.")
    for uid in sorted(package_ids - set(by_id)):
        pending += 1
        run.err(
            "unsupported", "ITEM_UNREVIEWED", f"Unsupported item {uid} has no reviewer disposition."
        )
    if blocking:
        state = STATUS_BLOCKED
    elif pending:
        state = STATUS_PENDING
    run.set("unsupported", state)
    return {
        "unsupported": {
            "total": len(package_ids),
            "accepted": accepted,
            "pending": pending,
            "blocking": blocking,
        }
    }


def _completeness(
    run: _Run, review: Mapping[str, Any], ingestion: Mapping[str, Any]
) -> dict[str, Any]:
    conv = ingestion.get("conversion") if isinstance(ingestion.get("conversion"), dict) else None
    reviewed: dict[str, Any] = _as_dict(review.get("conversion"))
    out: dict[str, Any] | None = None
    if conv is not None:
        out = {k: conv.get(k) for k in ("complete", "converted", "partial", "unsupported")}
    if (
        conv is not None
        and conv.get("complete") is not True
        and reviewed.get("acknowledgedIncomplete") is not True
    ):
        run.err(
            "completeness",
            "INCOMPLETE_NOT_ACKNOWLEDGED",
            "The conversion is incomplete (partial or unsupported content); a reviewer must acknowledge it.",
        )
        run.set("completeness", STATUS_PENDING)
    else:
        run.set("completeness", STATUS_APPROVED)
    return {"conversion": out}


def _evaluate_review(
    *,
    package_sha256: str | None,
    extensions: Mapping[str, Any] | None,
    review_present: bool,
    review: Any,
    declared_source: Mapping[str, Any] | None,
    now: datetime,
) -> Governance:
    """The review.json gates (pure). Called only for packages that are external."""
    raw_ingestion = (extensions or {}).get(INGESTION_KEY)
    ingestion: Mapping[str, Any] = raw_ingestion if isinstance(raw_ingestion, dict) else {}
    base = {
        "reviewPresent": review_present,
        "declaredSource": dict(declared_source) if declared_source else None,
    }
    run = _Run()
    if not review_present:
        run.err(
            "integrity",
            "REVIEW_MISSING",
            "No review record (review.json) exists for this externally sourced package.",
        )
        return Governance(
            True,
            STATUS_PENDING,
            {g: STATUS_PENDING for g in GATES},
            tuple(run.errors),
            {**base, **_package_summary(ingestion)},
        )
    if not isinstance(review, dict):
        run.err(
            "integrity",
            "REVIEW_MALFORMED",
            "review.json is unreadable, too large or not a JSON object.",
            structural=True,
        )
        return Governance(
            True,
            STATUS_INVALID,
            {g: STATUS_BLOCKED for g in GATES},
            tuple(run.errors),
            {**base, **_package_summary(ingestion)},
        )
    summary: dict[str, Any] = {**base, **_package_summary(ingestion)}
    if review.get("schemaVersion") != SCHEMA_VERSION:
        run.err(
            "integrity",
            "SCHEMA_VERSION_UNSUPPORTED",
            f"review.json schemaVersion must be {SCHEMA_VERSION}.",
            structural=True,
        )
    bound = (
        review.get("package", {}).get("sha256") if isinstance(review.get("package"), dict) else None
    )
    stale = False
    if not isinstance(bound, str) or not _SHA.match(bound):
        run.err(
            "integrity",
            "PACKAGE_BINDING_MISSING",
            "review.package.sha256 is missing or malformed.",
            structural=True,
        )
    elif bound != package_sha256:
        stale = True
        run.err(
            "integrity",
            "REVIEW_STALE",
            "The review was made for a different package (SHA-256 differs); approval must be repeated.",
        )
        run.set("integrity", STATUS_BLOCKED)
    else:
        run.set("integrity", STATUS_APPROVED)
    summary.update(_rights(run, review))
    summary.update(_malware(run, review, package_sha256, now))
    summary.update(_privacy(run, review, ingestion))
    summary.update(_unsupported(run, review, ingestion))
    summary.update(_completeness(run, review, ingestion))

    verdict = review.get("review")
    overall = verdict.get("status") if isinstance(verdict, dict) else None
    reviewer = _text(verdict.get("reviewer"), 120) if isinstance(verdict, dict) else None
    reviewed_at: datetime | None = None
    if overall not in ("pending", "approved", "rejected"):
        run.err(
            "integrity",
            "REVIEW_STATUS_INVALID",
            "review.status must be pending, approved or rejected.",
            structural=True,
        )
        overall = "pending"
    if overall == "approved":
        if not reviewer:
            run.err("integrity", "REVIEWER_MISSING", "An approved review must name the reviewer.")
            run.set("integrity", STATUS_BLOCKED)
        reviewed_at, why = _when(
            verdict.get("reviewedAt") if isinstance(verdict, dict) else None, now
        )
        if reviewed_at is None:
            run.err("integrity", "REVIEWED_AT_INVALID", f"reviewedAt {why}.")
            run.set("integrity", STATUS_BLOCKED)
        seal = (
            review.get("integrity", {}).get("recordSha256")
            if isinstance(review.get("integrity"), dict)
            else None
        )
        if not isinstance(seal, str):
            run.err(
                "integrity",
                "REVIEW_UNSEALED",
                "An approved review must carry integrity.recordSha256 (seal it with the review tool).",
                structural=True,
            )
        elif seal != seal_digest(review):
            run.err(
                "integrity",
                "REVIEW_TAMPERED",
                "The review record was changed after it was sealed.",
                structural=True,
            )
    elif overall == "rejected":
        run.err("integrity", "REVIEW_REJECTED", "The reviewer rejected this package.")
        run.set("integrity", STATUS_BLOCKED)
    else:
        run.err("integrity", "REVIEW_PENDING", "The review is not yet approved.")
    summary["review"] = {
        "status": overall,
        "reviewer": reviewer,
        "reviewedAt": reviewed_at.isoformat()
        if reviewed_at
        else _text((verdict or {}).get("reviewedAt") if isinstance(verdict, dict) else None, 40),
    }
    gates = dict(run.gates)
    if run.structural:
        status = STATUS_INVALID
    elif stale:
        status = STATUS_STALE
    elif overall == "rejected" or any(s == STATUS_BLOCKED for s in gates.values()):
        status = STATUS_BLOCKED
    elif overall != "approved" or any(s != STATUS_APPROVED for s in gates.values()):
        status = STATUS_PENDING
    else:
        status = STATUS_APPROVED
    return Governance(True, status, gates, tuple(run.errors), summary)


def _package_summary(ingestion: Mapping[str, Any]) -> dict[str, Any]:
    return {"packageDeclaresIngestion": bool(ingestion)}


# ----------------------------------------------------------------------------- trusted authority
@dataclass(frozen=True)
class Authority:
    """Server-side facts the package folder cannot forge (see ``dataset_trust``), all plain data.

    * ``registration``: the platform's own classification of this catalogue key
      (``{"classification": "external"|"native", "sourceType", "sourceReference", "packageSha256", ...}``).
    * ``decision``: the NEWEST authenticated reviewer decision for the key (approved / rejected / revoked).
    * ``scan``: the newest server-executed malware scan of THIS package SHA-256.
    * ``strict``: unclassified packages (no registration, no markers) are blocked, not assumed native.
    * ``available``: the trusted store could be read. If not, nothing is approved (fail closed).

    The default (``EMPTY``) is "nothing is known": an external package then has no approval and no scan.
    """

    registration: Mapping[str, Any] | None = None
    decision: Mapping[str, Any] | None = None
    scan: Mapping[str, Any] | None = None
    strict: bool = False
    available: bool = True
    #: SHA-256 digests of this key's packages registered as NATIVE (one pin per package version)
    native_pins: frozenset[str] = frozenset()


EMPTY_AUTHORITY = Authority()


def _scan_state(
    scan: Mapping[str, Any] | None, package_sha256: str | None, now: datetime
) -> tuple[str, dict[str, Any], str | None]:
    """(gate state, summary, error code) for the server-recorded scan of this package."""
    if scan is None:
        return STATUS_PENDING, {"status": "missing"}, "SERVER_SCAN_MISSING"
    status = str(scan.get("status"))
    name = (_text(scan.get("scannerName"), 80) or "").lower()
    out: dict[str, Any] = {
        "status": status,
        "scanner": _text(scan.get("scannerName"), 80),
        "scannerVersion": _text(scan.get("scannerVersion"), 80),
        "scannedAt": _text(scan.get("scannedAt"), 40),
        "filesScanned": scan.get("filesScanned"),
        "infectedCount": scan.get("infectedCount"),
        "evidence": scan.get("evidence") if isinstance(scan.get("evidence"), dict) else {},
    }
    if scan.get("packageSha256") != package_sha256:
        return STATUS_PENDING, {**out, "status": "stale"}, "SERVER_SCAN_STALE"
    if status == "infected":
        return STATUS_BLOCKED, out, "SERVER_SCAN_INFECTED"
    if status != "clean":
        return STATUS_BLOCKED, out, f"SERVER_SCAN_{status.upper()}"
    scanned = scan.get("filesScanned")
    when = scan.get("scannedAtDt")
    if (
        name not in APPROVED_SCANNERS
        or not out["scannerVersion"]
        or scan.get("infectedCount") != 0
        or not isinstance(scanned, int)
        or isinstance(scanned, bool)
        or scanned < 1
        or (isinstance(when, datetime) and when > now + _FUTURE_SLACK)
    ):
        return STATUS_BLOCKED, {**out, "status": "invalid"}, "SERVER_SCAN_INVALID"
    return STATUS_APPROVED, out, None


def _decision_state(
    decision: Mapping[str, Any] | None,
    package_sha256: str | None,
    review_digest: str | None,
) -> tuple[str, dict[str, Any], str | None]:
    """(gate state, summary, error code) for the newest authenticated reviewer decision."""
    if decision is None:
        return STATUS_PENDING, {"status": "none"}, "APPROVAL_MISSING"
    verdict = str(decision.get("decision"))
    out: dict[str, Any] = {
        "status": verdict,
        "reviewerId": decision.get("reviewerId"),
        "reviewer": decision.get("reviewerEmail"),
        "decidedAt": decision.get("decidedAt"),
        "reason": decision.get("reason"),
        "packageSha256": decision.get("packageSha256"),
        "authenticated": True,
    }
    if decision.get("packageSha256") != package_sha256:
        # the verdict (even a revocation) was about another package version of this key
        return STATUS_PENDING, {**out, "status": "stale"}, "APPROVAL_STALE"
    if verdict == "revoked":
        return STATUS_BLOCKED, out, "APPROVAL_REVOKED"
    if verdict == "rejected":
        return STATUS_BLOCKED, out, "APPROVAL_REJECTED"
    if verdict != "approved":
        return STATUS_BLOCKED, out, "APPROVAL_INVALID"
    if review_digest is None or decision.get("reviewSha256") != review_digest:
        return STATUS_PENDING, {**out, "status": "stale"}, "APPROVAL_STALE"
    return STATUS_APPROVED, out, None


def evaluate(
    *,
    package_sha256: str | None,
    extensions: Mapping[str, Any] | None,
    review_present: bool,
    review: Any,
    declared_source: Mapping[str, Any] | None = None,
    authority: Authority = EMPTY_AUTHORITY,
    now: datetime | None = None,
) -> Governance:
    """Decide whether the package may be offered for import. Never raises on bad input.

    A package is external (governance required) when it carries ANY marker (declared source, a review
    record, the converter's ingestion block) OR the server-side registry classifies its key as external.
    The registry is the authority; the markers are only additional triggers, so removing them from a
    writable folder cannot make a registered package native. External packages additionally need a
    server-executed clean scan and an authenticated reviewer approval (:class:`Authority`); the
    review.json gates alone can no longer approve anything."""
    now = now or datetime.now(UTC)
    registration = authority.registration
    registered_external = bool(registration and registration.get("classification") == "external")
    marker = is_external(
        declared_source=declared_source, extensions=extensions, review_present=review_present
    )
    if not authority.available:
        return Governance(
            True,
            STATUS_BLOCKED,
            {g: STATUS_BLOCKED for g in (*GATES, *AUTHORITY_GATES)},
            (
                GovernanceError(
                    "TRUST_UNAVAILABLE",
                    "approval",
                    "The governance authority store could not be read; nothing is offered for import.",
                ),
            ),
            {"reviewPresent": review_present, "trustAvailable": False},
        )
    pinned_native = bool(package_sha256 and package_sha256 in authority.native_pins) or bool(
        registration
        and registration.get("classification") == "native"
        and registration.get("packageSha256") == package_sha256
    )
    if not (marker or registered_external):
        if authority.strict and not pinned_native:
            return Governance(
                True,
                STATUS_BLOCKED,
                {g: STATUS_BLOCKED for g in AUTHORITY_GATES},
                (
                    GovernanceError(
                        "UNCLASSIFIED",
                        "approval",
                        "Strict classification is on: this package is not registered as native or external.",
                    ),
                ),
                {"reviewPresent": False, "unclassified": True},
            )
        return NOT_REQUIRED
    base = _evaluate_review(
        package_sha256=package_sha256,
        extensions=extensions,
        review_present=review_present,
        review=review,
        declared_source=declared_source,
        now=now,
    )
    errors = list(base.errors)
    gates = dict(base.gates)
    summary = dict(base.summary)
    status = base.status
    structural = False

    # provenance: the registered source must be the one the review and the catalogue declare
    if registered_external and registration is not None:
        reg_src = {
            "type": registration.get("sourceType"),
            "reference": registration.get("sourceReference"),
        }
        review_src = review.get("source") if isinstance(review, dict) else None
        declared = declared_source or None
        for label, other in (("review.json", review_src), ("catalog.json", declared)):
            if isinstance(other, dict) and (
                other.get("type") != reg_src["type"]
                or other.get("reference") != reg_src["reference"]
            ):
                errors.append(
                    GovernanceError(
                        "SOURCE_MISMATCH",
                        "integrity",
                        f"The source declared in {label} differs from the registered source.",
                    )
                )
                structural = True
        summary["registeredSource"] = reg_src
        summary["registeredAt"] = registration.get("registeredAt")
    summary["registeredExternal"] = registered_external

    review_digest = seal_digest(review) if isinstance(review, dict) else None
    scan_state, scan_summary, scan_err = _scan_state(authority.scan, package_sha256, now)
    appr_state, appr_summary, appr_err = _decision_state(
        authority.decision, package_sha256, review_digest
    )
    gates["scan"] = scan_state
    gates["approval"] = appr_state
    if scan_err:
        errors.append(GovernanceError(scan_err, "scan", f"Server malware scan: {scan_err}."))
    if appr_err:
        errors.append(GovernanceError(appr_err, "approval", f"Reviewer approval: {appr_err}."))
    summary["serverScan"] = scan_summary
    summary["approval"] = appr_summary
    summary["revoked"] = appr_summary["status"] == "revoked"

    if structural:
        status = STATUS_INVALID
    elif appr_err == "APPROVAL_REVOKED":
        status = STATUS_REVOKED
    elif status == STATUS_APPROVED:
        if STATUS_BLOCKED in (scan_state, appr_state):
            status = STATUS_BLOCKED
        elif STATUS_PENDING in (scan_state, appr_state):
            status = STATUS_PENDING
    return Governance(True, status, gates, tuple(errors), summary)

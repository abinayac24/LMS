"""Platform review and governed draft import of Moodle submissions: the rules shared by both sides.

There is ONE governance path. A converted submission is registered in the SAME trusted, append-only store as every
other external package (``dataset_source_registrations`` / ``dataset_scan_records`` / ``dataset_review_decisions``,
migration 0022), keyed by the submission's unique dataset key and bound to the package SHA-256. Only a platform
administrator writes it (``app.modules.platform.moodle_review``). Nothing here approves anything; this module only
decides whether the facts that ARE in the store allow an approval (platform side) or an import (tenant side), so the
two sides can never disagree.

The reviewer's confirmations (rights verified, privacy reviewed, disposition of unsupported activities) are kept as a
``review`` record on the submission row; its digest is bound into the approval, so changing it afterwards makes the
approval stale. A decision is never stored on the tenant row: the store is the single source of truth.
"""

from typing import Any

from app.modules.lms.moodle_models import MoodleSubmission
from app.modules.lms.services import dataset_governance as gov
from app.modules.lms.services import dataset_trust as trust

REVIEW_VERSION = 1
SOURCE_TYPE = "moodle_submission"
DISPOSITIONS = ("excluded_acknowledged", "manual_followup")
REVIEWABLE = ("awaiting_platform_review", "import_failed")  # states a decision may be recorded for
IMPORTABLE = ("awaiting_platform_review", "import_failed")
MAX_IMPORT_ATTEMPTS = 5


def source_reference(row: MoodleSubmission) -> str:
    """Binds the registration to ONE institution and ONE submission."""
    return f"{row.tenant_id}/{row.id}"


def rights_problems(claim: dict[str, Any] | None) -> list[str]:
    """Provenance and rights the reviewer must see before approving. The claim is what the uploader typed; the
    reviewer verifies it, but an empty or partial claim can never be approved."""
    claim = claim or {}
    problems: list[str] = []
    if not str(claim.get("rightsHolder", "")).strip():
        problems.append("rightsHolder")
    if not (str(claim.get("licence", "")).strip() or str(claim.get("grantReference", "")).strip()):
        problems.append("licence or grantReference")
    return problems


def unsupported_count(row: MoodleSubmission) -> int:
    conv = row.conversion if isinstance(row.conversion, dict) else {}
    return int(conv.get("unsupportedCount") or 0)


def build_review(
    row: MoodleSubmission,
    *,
    scan_record_id: str,
    disposition: str | None,
    note: str | None,
) -> dict[str, Any]:
    """The record whose digest the approval is bound to. Reviewer identity and time live in the decision row."""
    return {
        "version": REVIEW_VERSION,
        "tenantId": str(row.tenant_id),
        "submissionId": str(row.id),
        "datasetKey": row.dataset_key,
        "packageSha256": row.package_sha256,
        "originalSha256": row.sha256,
        "rightsClaim": row.rights_claim or {},
        "rightsVerified": True,
        "privacyReviewed": True,
        "scanRecordId": scan_record_id,
        "unsupportedCount": unsupported_count(row),
        "unsupportedDisposition": disposition,
        "note": (note or "").strip() or None,
    }


def review_digest(record: dict[str, Any]) -> str:
    return gov.seal_digest(record)


def approval_problems(row: MoodleSubmission, disposition: str | None) -> list[tuple[str, str]]:
    """Why a reviewer cannot approve yet (the scan is checked by the caller against the store)."""
    out: list[tuple[str, str]] = []
    if row.status not in REVIEWABLE or not row.package_sha256 or not row.package_storage_key:
        out.append(("NOT_REVIEWABLE", "The submission has no validated package to review."))
    missing = rights_problems(row.rights_claim)
    if missing:
        out.append(
            (
                "RIGHTS_INCOMPLETE",
                "Provenance and rights documentation is incomplete: " + ", ".join(missing) + ".",
            )
        )
    if row.validation is None or (row.validation or {}).get("status") != "valid":
        out.append(("VALIDATION_NOT_PASSED", "The package validation did not pass."))
    if unsupported_count(row) > 0 and disposition not in DISPOSITIONS:
        out.append(
            (
                "UNSUPPORTED_DISPOSITION_REQUIRED",
                "The package has unsupported activities; record a disposition for them.",
            )
        )
    return out


def import_problems(t: trust.Trust, row: MoodleSubmission) -> list[tuple[str, str]]:
    """Every reason this submission may NOT be imported right now, from the trusted store and the row. Empty list =
    the governance conditions hold. Used at request time and again, independently, by the worker."""
    out: list[tuple[str, str]] = []
    key, sha = row.dataset_key or "", row.package_sha256 or ""
    if not t.available:
        return [
            ("GOVERNANCE_UNAVAILABLE", "The governance store cannot be read; nothing is imported.")
        ]
    if not key or not sha:
        return [("NO_PACKAGE", "There is no validated package for this submission.")]
    reg = t.registrations.get(key)
    if (
        not reg
        or reg.get("sourceType") != SOURCE_TYPE
        or reg.get("sourceReference") != source_reference(row)
    ):
        out.append(("NOT_REGISTERED", "The platform has not registered this submission."))
    dec = t.decisions.get(key)
    if not dec:
        out.append(
            ("PLATFORM_APPROVAL_REQUIRED", "A platform reviewer has not approved this package.")
        )
    elif dec.get("decision") != "approved":
        out.append(
            (
                "PLATFORM_APPROVAL_" + str(dec.get("decision", "")).upper(),
                f"The platform decision is '{dec.get('decision')}'; the package cannot be imported.",
            )
        )
    elif dec.get("packageSha256") != sha:
        out.append(("APPROVAL_STALE", "The approval is for a different package file."))
    else:
        review = row.review if isinstance(row.review, dict) else None
        if (
            review is None
            or review_digest(review) != dec.get("reviewSha256")
            or review.get("packageSha256") != sha
            or review.get("submissionId") != str(row.id)
            or review.get("tenantId") != str(row.tenant_id)
        ):
            out.append(("APPROVAL_STALE", "The review record changed after the approval."))
    scan = t.scans.get((key, sha))
    if scan is None or scan.get("status") != "clean":
        out.append(
            ("SCAN_NOT_CLEAN", "A clean server malware scan of this exact package is required.")
        )
    return out


def decision_view(t: trust.Trust, row: MoodleSubmission) -> dict[str, Any]:
    """Tenant-safe view of the platform state: no reviewer identity, just the verdict and the reason."""
    key, sha = row.dataset_key or "", row.package_sha256 or ""
    dec = t.decisions.get(key)
    scan = t.scans.get((key, sha))
    if not dec:
        state = "pending"
    elif dec.get("packageSha256") != sha:
        state = "stale"
    else:
        state = str(dec["decision"])
    return {
        "state": state,
        "reason": dec.get("reason") if dec and state != "pending" else None,
        "decidedAt": dec.get("decidedAt") if dec and state != "pending" else None,
        "scanStatus": scan.get("status") if scan else None,
        "problems": [c for c, _ in import_problems(t, row)]
        if t.available
        else ["GOVERNANCE_UNAVAILABLE"],
    }

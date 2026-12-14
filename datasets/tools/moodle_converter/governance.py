"""Handoff to the platform's governance gate: an UNAPPROVED review template.

The converter never approves anything. It writes ``review.template.json`` next to its output: a review record
(contract: ``backend/app/modules/lms/services/dataset_governance.py``, governance ``2026-12-governance-1``)
that is bound to the exact ZIP it just built and in which EVERY decision is still pending:

* rights: ``pending``. Values the operator supplied with ``--provenance`` are copied in as a convenience and
  marked ``prefilledFromOperatorInput``; they are unverified and nobody has approved them.
* malware: ``pending``, no scanner, no result. The converter has no scanner and invents none.
* privacy: ``pending``, the e-mail policy that was actually applied (and whether the opt-out was used), and
  one ``pending`` entry per possible phone number / personal identifier it flagged (kind and location only).
* unsupported: one ``pending`` entry per unsupported item, using the ids the package itself carries.
* review: ``pending``, no reviewer, no time, no integrity seal.

A person fills it in, runs a malware scan with the approved scanner, and seals it with
``datasets/tools/governance_review.py``. The template is deliberately named so the catalogue ignores it
(the catalogue reads ``review.json`` only). The converter never imports the backend; the contract is
duplicated here on purpose and kept honest by a cross-check test.
"""

from typing import Any

from .cim import CimCourse
from .privacy import POLICY_VERSION

GOVERNANCE_VERSION = "2026-12-governance-1"
SCHEMA_VERSION = 1
TEMPLATE_NAME = "review.template.json"
SOURCE_TYPE = "moodle_mbz"


def build_review_template(course: CimCourse, package_sha256: str, ingestion: dict[str, Any], source_reference: str) -> dict[str, Any]:
    """Unapproved review record for the package whose ZIP has ``package_sha256``. Pure; writes nothing."""
    privacy = ingestion.get("privacy", {})
    rights: dict[str, Any] = {"status": "pending"}
    if course.rights is not None and course.rights.as_dict():
        rights.update(course.rights.as_dict())
        rights["prefilledFromOperatorInput"] = True  # supplied, unverified, not approved
    template: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "governanceVersion": GOVERNANCE_VERSION,
        "package": {"sha256": package_sha256},
        "source": {"type": SOURCE_TYPE, "reference": source_reference},
        "rights": rights,
        "malware": {"status": "pending"},
        "privacy": {
            "status": "pending",
            "policyVersion": privacy.get("policyVersion") or POLICY_VERSION,
            "emailPolicy": privacy.get("emailPolicy"),
            "emailOptOut": bool(privacy.get("emailOptOut")),
            "findings": [
                {"id": f["id"], "kind": f["kind"], "inCode": f["inCode"], "lessons": f["lessons"], "disposition": "pending"}
                for f in privacy.get("identifierFindings", [])
            ],
        },
        "unsupported": [
            {"id": u["id"], "activityType": u["activityType"], "activityId": u["activityId"], "title": u["title"],
             "reason": u["reason"], "disposition": "pending"}
            for u in ingestion.get("unsupported", [])
        ],
        "conversion": {"acknowledgedIncomplete": False, **{k: v for k, v in ingestion.get("conversion", {}).items() if k != "structureIssues"}},
        "review": {"status": "pending", "reviewer": None, "reviewedAt": None},
    }
    if privacy.get("emailOptOut"):
        template["privacy"]["optOutJustification"] = ""  # the reviewer must explain why redaction was switched off
    return template

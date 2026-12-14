"""Unit tests for the governance gate of externally sourced packages (no database, no server, no network).

Covers the pure validator (``services/dataset_governance``), its wiring into the catalogue (a blocked package
is listed but never import-ready, so selection, preview, import, retry and update-copy are all refused through
the same ``import_ready`` rule), the API representation, and backward compatibility of native packages.
All fixtures are synthetic.
"""

import asyncio
import copy
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from app.modules.lms import catalog_api
from app.modules.lms.services import dataset_catalog as catalog
from app.modules.lms.services import dataset_governance as gov
from app.modules.lms.services import dataset_trust as trust_store

from tests.test_dataset_catalog_units import add, listing, manifest, settings_for, zip_bytes

pytestmark = pytest.mark.usefixtures("empty_trust")

SHA = "a" * 64
NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
UNSUPPORTED = [
    {
        "id": "U001",
        "activityType": "quiz",
        "activityId": "quiz:27",
        "title": "Quiz 1",
        "reason": "ASSESSMENT_NOT_SUPPORTED",
    },
    {
        "id": "U002",
        "activityType": "forum",
        "activityId": "forum:3",
        "title": "Forum",
        "reason": "COLLABORATIVE_ACTIVITY",
    },
]
FINDINGS = [
    {"id": "P001", "kind": "phone", "lessons": ["m01-l001"]},
    {"id": "P002", "kind": "national_id", "lessons": []},
]


def ingestion(
    *,
    unsupported: Any = UNSUPPORTED,
    findings: Any = FINDINGS,
    complete: bool = False,
    email_policy: str = "redact",
) -> dict[str, Any]:
    return {
        gov.INGESTION_KEY: {
            "unsupported": copy.deepcopy(unsupported),
            "privacy": {
                "policyVersion": "2026-12-privacy-1",
                "emailPolicy": email_policy,
                "identifierFindings": copy.deepcopy(findings),
            },
            "conversion": {
                "complete": complete,
                "converted": 5,
                "partial": 1,
                "unsupported": len(unsupported),
            },
        }
    }


def review(
    sha: str = SHA,
    *,
    unsupported: Any = UNSUPPORTED,
    findings: Any = FINDINGS,
    email_policy: str = "redact",
    seal: bool = True,
) -> dict[str, Any]:
    """A fully approved, sealed review record for ``ingestion()``'s package."""
    record: dict[str, Any] = {
        "schemaVersion": 1,
        "governanceVersion": gov.GOVERNANCE_VERSION,
        "package": {"sha256": sha},
        "source": {"type": "moodle_backup", "reference": "backup-0123456789ab"},
        "rights": {
            "status": "approved",
            "rightsHolder": "Synthetic Test Org",
            "licence": "CC-BY-4.0",
            "licenceUrl": "https://creativecommons.org/licenses/by/4.0/",
            "grantReference": "TEST-GRANT-1",
            "grantScope": "internal-only",
        },
        "malware": {
            "status": "clean",
            "scanner": {"name": "ClamAV", "version": "1.4.0"},
            "scannedAt": "2026-12-06T10:00:00Z",
            "filesScanned": 12,
            "infectedCount": 0,
            "packageSha256": sha,
        },
        "privacy": {
            "status": "approved",
            "policyVersion": "2026-12-privacy-1",
            "emailPolicy": email_policy,
            "emailOptOut": email_policy == "keep",
            "findings": [{"id": f["id"], "disposition": "false_positive"} for f in findings],
        },
        "unsupported": [
            {"id": u["id"], "disposition": "accepted_limitation", "note": "Re-create manually"}
            for u in unsupported
        ],
        "conversion": {"acknowledgedIncomplete": True},
        "review": {
            "status": "approved",
            "reviewer": "Reviewer One",
            "reviewedAt": "2026-12-06T11:00:00Z",
        },
    }
    if email_policy == "keep":
        record["privacy"]["optOutJustification"] = (
            "Contact addresses are the course's public support mailbox."
        )
    if seal:
        record["integrity"] = {"recordSha256": gov.seal_digest(record)}
    return record


def seal(record: dict[str, Any]) -> dict[str, Any]:
    record["integrity"] = {"recordSha256": gov.seal_digest(record)}
    return record


def authority(
    rec: Any,
    *,
    sha: str | None = SHA,
    decision: str | None = "approved",
    scan: str | None = "clean",
    registered: bool = False,
    **over: Any,
) -> gov.Authority:
    """Server-side facts: registered source, a clean server scan, an authenticated approval of this record."""
    digest = gov.seal_digest(rec) if isinstance(rec, dict) else None
    return gov.Authority(
        registration={
            "classification": "external",
            "sourceType": "moodle_backup",
            "sourceReference": "backup-0123456789ab",
        }
        if registered
        else None,
        decision={
            "decision": decision,
            "packageSha256": sha,
            "reviewSha256": digest,
            "reviewerId": "00000000-0000-0000-0000-000000000001",
            "reviewerEmail": "reviewer@example.org",
            "decidedAt": "2026-12-06T12:00:00+00:00",
            "reason": "checked",
        }
        if decision
        else None,
        scan={
            "status": scan,
            "packageSha256": sha,
            "scannerName": "ClamAV",
            "scannerVersion": "ClamAV 1.4.0",
            "filesScanned": 12,
            "infectedCount": 0,
            "scannedAt": "2026-12-06T11:00:00+00:00",
            "scannedAtDt": datetime(2026, 12, 6, 11, 0, tzinfo=UTC),
            "evidence": {},
        }
        if scan
        else None,
        **over,
    )


def trust_for(key: str, sha: str, rec: Any, **kw: Any) -> trust_store.Trust:
    a = authority(rec, sha=sha, registered=True, **kw)
    return trust_store.Trust(
        registrations={key: dict(a.registration)} if a.registration else {},
        decisions={key: dict(a.decision)} if a.decision else {},
        scans={(key, sha): dict(a.scan)} if a.scan else {},
    )


def evaluate(
    rec: Any = "default",
    *,
    sha: str | None = SHA,
    ext: Any = "default",
    present: bool = True,
    declared: Any = None,
    auth: gov.Authority | None = None,
) -> gov.Governance:
    record = review() if rec == "default" else rec
    return gov.evaluate(
        package_sha256=sha,
        extensions=ingestion() if ext == "default" else ext,
        review_present=present,
        review=record,
        declared_source=declared,
        authority=auth if auth is not None else authority(record, sha=sha),
        now=NOW,
    )


def codes(g: gov.Governance) -> set[str]:
    return {e.code for e in g.errors}


# ---------------------------------------------------------------------------- native packages
def test_native_package_is_exempt() -> None:
    g = gov.evaluate(
        package_sha256=SHA, extensions=None, review_present=False, review=None, now=NOW
    )
    assert (g.required, g.status, g.approved, g.problem_codes()) == (
        False,
        "not_required",
        True,
        (),
    )
    # a manifest with unrelated extensions is still native
    assert gov.evaluate(
        package_sha256=SHA, extensions={"vendor": {}}, review_present=False, review=None, now=NOW
    ).approved


@pytest.mark.parametrize("how", ["declared", "extension", "review_file"])
def test_any_external_marker_makes_governance_mandatory(how: str) -> None:
    kwargs: dict[str, Any] = {
        "package_sha256": SHA,
        "extensions": None,
        "review_present": False,
        "review": None,
        "now": NOW,
    }
    if how == "declared":
        kwargs["declared_source"] = {"type": "x", "reference": "y"}
    elif how == "extension":
        kwargs["extensions"] = ingestion()
    else:
        kwargs["review_present"] = True
    g = gov.evaluate(**kwargs)
    assert g.required and not g.approved and g.problem_codes()


# ---------------------------------------------------------------------------- the approved path
def test_complete_governance_evidence_is_approved() -> None:
    g = evaluate()
    assert (g.status, g.approved, g.problem_codes(), g.errors) == ("approved", True, (), ())
    assert set(g.gates) == {*gov.GATES, *gov.AUTHORITY_GATES} and set(g.gates.values()) == {"approved"}
    s = g.summary
    assert s["source"] == {"type": "moodle_backup", "reference": "backup-0123456789ab"}
    assert s["rights"]["grantReference"] == "TEST-GRANT-1" and s["malware"]["scanner"] == "ClamAV"
    assert s["unsupported"] == {"total": 2, "accepted": 2, "pending": 0, "blocking": 0}
    assert s["conversion"]["complete"] is False and s["review"]["reviewer"] == "Reviewer One"


def test_missing_review_is_pending_and_blocks() -> None:
    g = evaluate(None, present=False)
    assert (
        g.status == "pending"
        and g.problem_codes() == ("GOVERNANCE_REVIEW_MISSING",)
        and "REVIEW_MISSING" in codes(g)
    )


# ---------------------------------------------------------------------------- rights gate
@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (lambda r: r.pop("source"), "SOURCE_MISSING"),
        (lambda r: r["source"].update(reference=""), "SOURCE_MISSING"),
        (lambda r: r["source"].update(type="Bad Type"), "SOURCE_MISSING"),
        (lambda r: r["rights"].pop("rightsHolder"), "RIGHTS_HOLDER_MISSING"),
        (lambda r: r["rights"].update(licence="  "), "LICENCE_MISSING"),
        (lambda r: r["rights"].pop("grantReference"), "GRANT_REFERENCE_MISSING"),
        (lambda r: r["rights"].update(grantScope="everyone"), "GRANT_SCOPE_INVALID"),
        (
            lambda r: r["rights"].update(licenceUrl="http://insecure.example.org"),
            "LICENCE_URL_INVALID",
        ),
    ],
)
def test_missing_or_invalid_rights_evidence_blocks_even_when_marked_approved(
    mutate: Any, code: str
) -> None:
    rec = review(seal=False)
    mutate(rec)
    g = evaluate(seal(rec))
    assert not g.approved and g.gates["rights"] == "blocked" and code in codes(g)
    assert g.problem_codes() == ("GOVERNANCE_RIGHTS",)


def test_rights_not_approved_states() -> None:
    for status, gate in (("pending", "pending"), ("rejected", "blocked")):
        rec = review(seal=False)
        rec["rights"]["status"] = status
        g = evaluate(seal(rec))
        assert not g.approved and g.gates["rights"] == gate


def test_rights_section_absent_is_pending_not_invented() -> None:
    rec = review(seal=False)
    del rec["rights"]
    g = evaluate(seal(rec))
    assert g.gates["rights"] == "pending" and "RIGHTS_MISSING" in codes(g) and not g.approved


# ---------------------------------------------------------------------------- malware gate
def test_missing_scan_evidence_blocks() -> None:
    rec = review(seal=False)
    del rec["malware"]
    g = evaluate(seal(rec))
    assert (
        g.gates["malware"] == "pending"
        and "SCAN_MISSING" in codes(g)
        and g.problem_codes() == ("GOVERNANCE_MALWARE",)
    )


@pytest.mark.parametrize(
    ("status", "code", "gate"),
    [
        ("infected", "SCAN_INFECTED", "blocked"),
        ("failed", "SCAN_FAILED", "blocked"),
        ("pending", "SCAN_PENDING", "pending"),
    ],
)
def test_non_clean_scan_states_block(status: str, code: str, gate: str) -> None:
    rec = review(seal=False)
    rec["malware"]["status"] = status
    g = evaluate(seal(rec))
    assert not g.approved and g.gates["malware"] == gate and code in codes(g)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda m: m["scanner"].update(name="SomeHomegrownScanner"),
        lambda m: m["scanner"].update(name=""),
        lambda m: m["scanner"].pop("version"),
        lambda m: m.pop("scannedAt"),
        lambda m: m.update(scannedAt="yesterday"),
        lambda m: m.update(scannedAt="2026-12-07T10:00:00"),  # no time zone
        lambda m: m.update(scannedAt=(NOW + timedelta(days=2)).isoformat()),  # future
        lambda m: m.update(infectedCount=1),
        lambda m: m.update(infectedCount=True),
        lambda m: m.pop("infectedCount"),
        lambda m: m.update(filesScanned=0),
        lambda m: m.update(packageSha256="b" * 64),
        lambda m: m.pop("packageSha256"),
        lambda m: m.update(scanner="clamav"),  # wrong shape
    ],
)
def test_invalid_scanner_evidence_is_rejected(mutate: Any) -> None:
    rec = review(seal=False)
    mutate(rec["malware"])
    g = evaluate(seal(rec))
    assert (
        not g.approved and g.gates["malware"] == "blocked" and "SCAN_EVIDENCE_INVALID" in codes(g)
    )
    assert g.summary["malware"]["status"] == "invalid"


def test_file_type_checks_do_not_count_as_a_scan() -> None:
    rec = review(seal=False)
    rec["malware"] = {
        "status": "clean",
        "scanner": {"name": "magic-bytes", "version": "1"},
        "scannedAt": "2026-12-06T10:00:00Z",
        "filesScanned": 3,
        "infectedCount": 0,
        "packageSha256": SHA,
    }
    assert not evaluate(seal(rec)).approved


# ---------------------------------------------------------------------------- integrity: stale and tampered
def test_review_bound_to_another_package_is_stale() -> None:
    g = evaluate(review(sha="c" * 64))  # review made for a different ZIP
    assert (
        g.status == "stale"
        and g.problem_codes() == ("GOVERNANCE_REVIEW_STALE",)
        and "REVIEW_STALE" in codes(g)
    )


def test_modified_zip_after_review_invalidates_the_approval() -> None:
    assert evaluate(sha=SHA).approved
    g = evaluate(sha=hashlib.sha256(b"the zip changed").hexdigest())
    assert not g.approved and g.status == "stale"


def test_review_cannot_be_approved_by_editing_without_resealing() -> None:
    rec = review()
    rec["review"]["reviewer"] = "Somebody Else"  # edit after sealing
    g = evaluate(rec)
    assert (
        g.status == "invalid"
        and "REVIEW_TAMPERED" in codes(g)
        and g.problem_codes() == ("GOVERNANCE_REVIEW_INVALID",)
    )


def test_flipping_pending_to_approved_by_hand_is_detected() -> None:
    rec = review(seal=False)
    rec["review"]["status"] = "pending"
    seal(rec)
    rec["review"]["status"] = "approved"  # hand edit
    assert evaluate(rec).status == "invalid"


def test_approved_review_without_seal_is_invalid() -> None:
    g = evaluate(review(seal=False))
    assert g.status == "invalid" and "REVIEW_UNSEALED" in codes(g)


@pytest.mark.parametrize("bad", [None, [], "approved", 5])
def test_malformed_review_records(bad: Any) -> None:
    g = evaluate(bad)
    assert g.status == "invalid" and not g.approved and "REVIEW_MALFORMED" in codes(g)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.update(schemaVersion=2),
        lambda r: r.pop("package"),
        lambda r: r["package"].update(sha256="not-a-sha"),
        lambda r: r["review"].update(status="maybe"),
        lambda r: r["rights"].update(status="whatever"),
        lambda r: r["malware"].update(status="mostly-clean"),
        lambda r: r["privacy"].update(status="done"),
        lambda r: r["privacy"].update(emailOptOut="no"),
        lambda r: r["privacy"].update(findings="none"),
        lambda r: r.update(unsupported={"U001": "ok"}),
    ],
)
def test_structurally_invalid_records_are_never_approved(mutate: Any) -> None:
    rec = review(seal=False)
    mutate(rec)
    g = evaluate(seal(rec))
    assert not g.approved and g.status in ("invalid", "stale")


def test_approved_review_needs_reviewer_and_time() -> None:
    for patch in (
        {"reviewer": ""},
        {"reviewedAt": ""},
        {"reviewedAt": (NOW + timedelta(days=1)).isoformat()},
    ):
        rec = review(seal=False)
        rec["review"].update(patch)
        assert not evaluate(seal(rec)).approved


def test_rejected_review_blocks() -> None:
    rec = review(seal=False)
    rec["review"]["status"] = "rejected"
    g = evaluate(seal(rec))
    assert g.status == "blocked" and "REVIEW_REJECTED" in codes(g)


# ---------------------------------------------------------------------------- privacy gate
def test_email_redaction_policy_is_recorded_and_checked_against_the_conversion() -> None:
    g = evaluate()
    assert (
        g.summary["privacy"]["emailPolicy"] == "redact"
        and g.summary["privacy"]["emailOptOut"] is False
    )
    rec = review(seal=False)
    rec["privacy"]["emailPolicy"] = "keep"
    rec["privacy"]["emailOptOut"] = True
    rec["privacy"]["optOutJustification"] = "x"
    assert "EMAIL_POLICY_MISMATCH" in codes(
        evaluate(seal(rec))
    )  # the package was converted with redact


def test_email_opt_out_is_recorded_and_needs_a_justification() -> None:
    ext = ingestion(email_policy="keep")
    ok = evaluate(review(email_policy="keep"), ext=ext)
    assert ok.approved and ok.summary["privacy"]["emailOptOut"] is True
    rec = review(email_policy="keep", seal=False)
    del rec["privacy"]["optOutJustification"]
    g = evaluate(seal(rec), ext=ext)
    assert (
        not g.approved
        and "OPT_OUT_UNJUSTIFIED" in codes(g)
        and g.problem_codes() == ("GOVERNANCE_PRIVACY",)
    )


def test_opt_out_flag_must_match_the_policy() -> None:
    rec = review(seal=False)
    rec["privacy"]["emailOptOut"] = True  # redact policy but opt-out true
    assert "EMAIL_OPT_OUT_INCONSISTENT" in codes(evaluate(seal(rec)))


def test_unreviewed_personal_identifier_findings_block() -> None:
    rec = review(seal=False)
    rec["privacy"]["findings"] = []
    g = evaluate(seal(rec))
    assert (
        g.gates["privacy"] == "pending"
        and codes(g) >= {"FINDING_UNREVIEWED"}
        and g.summary["privacy"]["unresolved"] == 2
    )
    assert g.problem_codes() == ("GOVERNANCE_PRIVACY",)


def test_pending_remediation_and_rejected_findings_block() -> None:
    for disposition, gate in (
        ("pending", "pending"),
        ("remediation_required", "blocked"),
        ("rejected", "blocked"),
    ):
        rec = review(seal=False)
        rec["privacy"]["findings"][0]["disposition"] = disposition
        assert evaluate(seal(rec)).gates["privacy"] == gate, disposition


def test_accepted_finding_needs_a_note_and_false_positive_does_not() -> None:
    rec = review(seal=False)
    rec["privacy"]["findings"][0]["disposition"] = "accepted"
    assert "FINDING_NOTE_MISSING" in codes(evaluate(seal(rec)))
    rec["privacy"]["findings"][0]["note"] = "Published support number of the institution"
    assert evaluate(seal(rec)).approved


def test_privacy_review_must_be_confirmed_even_with_no_findings() -> None:
    ext = ingestion(findings=[])
    rec = review(findings=[], seal=False)
    rec["privacy"]["status"] = "pending"
    g = evaluate(seal(rec), ext=ext)
    assert (
        g.gates["privacy"] == "pending" and "PRIVACY_NOT_CONFIRMED" in codes(g) and not g.approved
    )
    rec["privacy"]["status"] = "approved"
    assert evaluate(seal(rec), ext=ext).approved


def test_invented_finding_ids_are_invalid_but_reviewer_ids_are_allowed() -> None:
    rec = review(seal=False)
    rec["privacy"]["findings"].append({"id": "P999", "disposition": "false_positive"})
    assert evaluate(seal(rec)).status == "invalid"
    rec = review(seal=False)
    rec["privacy"]["findings"].append(
        {"id": "R001", "disposition": "accepted", "note": "found by eye, public number"}
    )
    assert evaluate(seal(rec)).approved


# ---------------------------------------------------------------------------- unsupported gate
def test_unsupported_items_without_a_disposition_block() -> None:
    rec = review(seal=False)
    rec["unsupported"] = rec["unsupported"][:1]  # U002 missing
    g = evaluate(seal(rec))
    assert (
        g.gates["unsupported"] == "pending"
        and "ITEM_UNREVIEWED" in codes(g)
        and g.problem_codes() == ("GOVERNANCE_UNSUPPORTED",)
    )
    assert g.summary["unsupported"]["pending"] == 1


def test_pending_disposition_blocks() -> None:
    rec = review(seal=False)
    rec["unsupported"][0] = {"id": "U001", "disposition": "pending"}
    g = evaluate(seal(rec))
    assert g.gates["unsupported"] == "pending" and not g.approved


@pytest.mark.parametrize("disposition", ["remediation_required", "rejected"])
def test_rejected_or_remediation_items_block_distinctly(disposition: str) -> None:
    rec = review(seal=False)
    rec["unsupported"][1] = {"id": "U002", "disposition": disposition, "note": "n"}
    g = evaluate(seal(rec))
    assert (
        g.gates["unsupported"] == "blocked"
        and "ITEM_BLOCKING" in codes(g)
        and g.summary["unsupported"]["blocking"] == 1
    )


def test_approved_limitations_pass_but_need_a_note() -> None:
    rec = review(seal=False)
    rec["unsupported"][0] = {"id": "U001", "disposition": "accepted_limitation"}
    g = evaluate(seal(rec))
    assert g.gates["unsupported"] == "blocked" and "LIMITATION_NOTE_MISSING" in codes(g)
    assert evaluate().approved


def test_a_reviewer_cannot_mark_unconverted_content_converted() -> None:
    for entry in (
        {"id": "U001", "disposition": "converted", "note": "n"},
        {"id": "U001", "status": "converted", "disposition": "accepted_limitation", "note": "n"},
    ):
        rec = review(seal=False)
        rec["unsupported"][0] = entry
        g = evaluate(seal(rec))
        assert g.status == "invalid" and "DISPOSITION_CONVERTED" in codes(g)


def test_unknown_duplicate_and_invalid_items() -> None:
    for patch, code in (
        (
            [{"id": "U777", "disposition": "accepted_limitation", "note": "n"}],
            "UNSUPPORTED_UNKNOWN",
        ),
        (
            [{"id": "U001", "disposition": "accepted_limitation", "note": "n"}],
            "UNSUPPORTED_DUPLICATE",
        ),
        ([{"id": "U003", "disposition": "ignored"}], "DISPOSITION_INVALID"),
    ):
        rec = review(seal=False)
        rec["unsupported"] += patch
        g = evaluate(seal(rec))
        assert g.status == "invalid" and code in codes(g), code


def test_incomplete_conversion_must_be_acknowledged() -> None:
    rec = review(seal=False)
    rec["conversion"] = {}
    g = evaluate(seal(rec))
    assert g.gates["completeness"] == "pending" and g.problem_codes() == (
        "GOVERNANCE_COMPLETENESS",
    )
    ok = evaluate(
        review(unsupported=[], findings=[]),
        ext=ingestion(unsupported=[], findings=[], complete=True),
    )
    rec2 = review(unsupported=[], findings=[], seal=False)
    rec2["conversion"] = {}
    assert (
        evaluate(seal(rec2), ext=ingestion(unsupported=[], findings=[], complete=True)).approved
        and ok.approved
    )


# ---------------------------------------------------------------------------- catalogue wiring
def external_zip(extra: dict[str, bytes] | None = None) -> bytes:
    doc = manifest()
    doc["extensions"] = ingestion()
    return zip_bytes(doc, extra)


def put_review(base: Path, key: str, record: Any) -> None:
    (base / key / "review.json").write_text(json.dumps(record), encoding="utf-8")


def test_native_package_is_unchanged_by_governance(tmp_path: Path) -> None:
    add(tmp_path, "native-course")
    e = listing(tmp_path)["native-course"]
    assert e.import_ready and e.problems == () and e.governance is None and e.source is None
    out = catalog_api._entry_dict(e, None, detail=False)
    assert (
        out["governance"] == {"required": False, "status": "not_required", "approved": True}
        and out["source"] is None
    )


def test_external_package_without_review_is_listed_but_not_import_ready(tmp_path: Path) -> None:
    add(tmp_path, "moodle-conv", external_zip())
    e = listing(tmp_path)["moodle-conv"]
    assert not e.import_ready and "GOVERNANCE_REVIEW_MISSING" in e.problems
    assert e.validation == "valid" and e.checksum == "verified"  # the package itself is fine
    assert e.as_default() is None  # so Dataset Setup can neither offer nor import it
    assert asyncio.run(catalog.alist_default_datasets(settings_for(tmp_path))) == []
    assert e.governance and e.governance["status"] == "pending"


def test_external_package_with_approved_review_is_import_ready(tmp_path: Path) -> None:
    path = add(tmp_path, "moodle-conv", external_zip())
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    rec = review(sha)
    put_review(tmp_path, "moodle-conv", rec)
    with trust_store.override(trust_for("moodle-conv", sha, rec)):
        e = listing(tmp_path)["moodle-conv"]
    assert (
        e.import_ready
        and e.problems == ()
        and e.governance
        and e.governance["status"] == "approved"
    )
    assert e.as_default() is not None
    out = catalog_api._entry_dict(e, None, detail=True)
    g = out["governance"]
    assert (
        g["status"] == "approved"
        and g["gates"]["malware"] == "approved"
        and g["conversion"]["complete"] is False
    )
    assert out["source"] == {"type": "moodle_backup", "reference": "backup-0123456789ab"}
    assert "backup.mbz" not in json.dumps(out)  # no backup file name anywhere in the response


def test_zip_replaced_after_review_makes_the_catalogue_entry_blocked(tmp_path: Path) -> None:
    path = add(tmp_path, "moodle-conv", external_zip())
    old_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    rec = review(old_sha)
    put_review(tmp_path, "moodle-conv", rec)
    with trust_store.override(trust_for("moodle-conv", old_sha, rec)):
        assert listing(tmp_path)["moodle-conv"].import_ready
    add(
        tmp_path,
        "moodle-conv",
        external_zip({"files/extra.pdf": b"%PDF-1.4\n" + b"1" * 64}),
        name=path.name,
    )  # new bytes, new sidecar
    with trust_store.override(trust_for("moodle-conv", old_sha, rec)):
        e = listing(tmp_path)["moodle-conv"]
    assert (
        not e.import_ready
        and "GOVERNANCE_REVIEW_STALE" in e.problems
        and e.governance["status"] == "stale"
    )  # type: ignore[index]


@pytest.mark.parametrize(
    ("mutate", "problem"),
    [
        (lambda r: r["rights"].pop("grantReference"), "GOVERNANCE_RIGHTS"),
        (lambda r: r["malware"].update(status="infected"), "GOVERNANCE_MALWARE"),
        (lambda r: r["privacy"].update(findings=[]), "GOVERNANCE_PRIVACY"),
        (lambda r: r.update(unsupported=[]), "GOVERNANCE_UNSUPPORTED"),
    ],
)
def test_each_gate_blocks_import_readiness_in_the_catalogue(
    tmp_path: Path, mutate: Any, problem: str
) -> None:
    path = add(tmp_path, "moodle-conv", external_zip())
    rec = review(hashlib.sha256(path.read_bytes()).hexdigest(), seal=False)
    mutate(rec)
    put_review(tmp_path, "moodle-conv", seal(rec))
    e = listing(tmp_path)["moodle-conv"]
    assert not e.import_ready and problem in e.problems
    assert catalog.PROBLEM_MESSAGES[problem]  # the UI shows an explanation, not a code


def test_malformed_and_oversized_review_files_block(tmp_path: Path) -> None:
    add(tmp_path, "moodle-conv", external_zip())
    (tmp_path / "moodle-conv" / "review.json").write_text("{not json", encoding="utf-8")
    e = listing(tmp_path)["moodle-conv"]
    assert not e.import_ready and "GOVERNANCE_REVIEW_INVALID" in e.problems
    (tmp_path / "moodle-conv" / "review.json").write_text(
        " " * (gov.MAX_REVIEW_BYTES + 10), encoding="utf-8"
    )
    assert "GOVERNANCE_REVIEW_INVALID" in listing(tmp_path)["moodle-conv"].problems


def test_declared_source_in_catalog_json_requires_a_review_even_without_ingestion_block(
    tmp_path: Path,
) -> None:
    add(
        tmp_path,
        "third-party",
        meta={"source": {"type": "exercism_export", "reference": "https://example.org/x"}},
    )
    e = listing(tmp_path)["third-party"]
    assert (
        not e.import_ready
        and "GOVERNANCE_REVIEW_MISSING" in e.problems
        and e.source == {"type": "exercism_export", "reference": "https://example.org/x"}
    )


def test_a_review_file_alone_marks_a_package_external(tmp_path: Path) -> None:
    add(tmp_path, "plain-looking")
    put_review(tmp_path, "plain-looking", {"schemaVersion": 1})
    assert not listing(tmp_path)["plain-looking"].import_ready


def test_governance_does_not_touch_checksum_validation_or_other_entries(tmp_path: Path) -> None:
    add(tmp_path, "native-course")
    add(tmp_path, "moodle-conv", external_zip())
    add(tmp_path, "bad-sum", digest="0" * 64)
    entries = listing(tmp_path)
    assert entries["native-course"].import_ready
    assert not entries["moodle-conv"].import_ready
    assert "CHECKSUM_MISMATCH" in entries["bad-sum"].problems


def test_dependencies_on_a_blocked_external_dataset_are_blocked_too(tmp_path: Path) -> None:
    add(tmp_path, "moodle-conv", external_zip())
    add(tmp_path, "needs-it", meta={"dependencies": ["moodle-conv"]})
    e = listing(tmp_path)["needs-it"]
    assert not e.import_ready and "DEPENDENCY_UNAVAILABLE" in e.problems


# ---------------------------------------------------------------------------- existing real packages
REPO = Path(__file__).resolve().parents[2]


def test_existing_native_datasets_in_the_repository_stay_exempt() -> None:
    base = REPO / "datasets"
    if not base.is_dir():
        pytest.skip("datasets/ is not next to the backend")
    entries = asyncio.run(catalog.alist_all(settings_for(base)))
    assert entries, "no datasets found"
    for e in entries:
        assert e.governance is None and e.source is None, (
            f"{e.key} unexpectedly requires governance"
        )
    pyf = next((e for e in entries if e.key == "python-fundamentals"), None)
    assert pyf is not None and pyf.import_ready and pyf.problems == ()

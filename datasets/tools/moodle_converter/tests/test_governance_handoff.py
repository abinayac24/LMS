"""Governance handoff tests: personal-identifier detection, the UNAPPROVED review template, and the review tool.

Synthetic data only; no network, database or file outside a temp folder. The backend contract module
(``dataset_governance``) is loaded by file path (it is standard-library only) to prove the converter's output and
the tool's seal agree with the platform's gate; those cross-checks skip when the backend is not next to the converter.
"""

import hashlib
import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from moodle_converter import cli
from moodle_converter.governance import GOVERNANCE_VERSION
from moodle_converter.privacy import scan_emails, scan_identifiers
from moodle_converter.tests import fixtures as F
from moodle_converter.tests.test_hardening import Base, mini_course

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS))
import governance_review as tool  # noqa: E402

BACKEND_GOV = Path(__file__).resolve().parents[4] / "backend" / "app" / "modules" / "lms" / "services" / "dataset_governance.py"

PHONE_PAGE = (
    "<p>Call the office on +91 98765 43210 or (555) 123-4567 for help.</p>"
    "<p>Aadhaar sample 1234 5678 9012, PAN ABCDE1234F, SSN 123-45-6789.</p>"
    "<p>Card 4111 1111 1111 1111 expires soon. Roll No: 21CS1042 applies.</p>"
    "<p>Write to helpdesk@northwind-synthetic-college.org too.</p>"
)


def load_backend_gate():  # type: ignore[no-untyped-def]
    if not BACKEND_GOV.is_file():
        raise unittest.SkipTest("backend source is not next to the converter")
    spec = importlib.util.spec_from_file_location("dataset_governance_under_test", BACKEND_GOV)
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    sys.modules[spec.name] = module  # type: ignore[union-attr]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


# ============================================================================== identifier detection
class IdentifierDetectionTests(unittest.TestCase):
    def kinds(self, text: str) -> list[str]:
        return [f.kind for f in scan_identifiers(text)]

    def test_phone_number_formats_are_flagged(self) -> None:
        for text in ("+91 98765 43210", "+44 20 7946 0958", "(555) 123-4567", "555-123-4567", "9876543210", "044-12345678"):
            with self.subTest(text=text):
                self.assertEqual(self.kinds(f"Call {text} today"), ["phone"], text)

    def test_other_identifiers_are_flagged_with_their_kind(self) -> None:
        self.assertEqual(self.kinds("PAN ABCDE1234F here"), ["national_id"])
        self.assertEqual(self.kinds("SSN 123-45-6789 here"), ["national_id"])
        self.assertEqual(self.kinds("id 1234 5678 9012 here"), ["national_id"])
        self.assertEqual(self.kinds("card 4111 1111 1111 1111"), ["payment_card"])
        self.assertEqual(self.kinds("Roll No: 21CS1042"), ["labelled_id"])
        self.assertEqual(self.kinds("Student ID 2026-0042-X"), ["labelled_id"])

    def test_ordinary_numbers_are_not_flagged(self) -> None:
        for text in ("on 2026-12-07 at 10:30", "Python 3.12.16", "port 8080 and 65535", "1, 2, 3, 4, 5", "price 1,234,567", "section 4.2.1",
                     "4111 1111 1111 1112",  # fails the Luhn check, so not a card
                     "version 20261207", "ISBN-free text"):
            with self.subTest(text=text):
                self.assertEqual(self.kinds(text), [], text)

    def test_matches_inside_code_are_still_flagged_but_marked(self) -> None:
        hits = scan_identifiers("Dial 555-123-4567\n\n```\ncall('555-987-6543')\n```\nand `098-7654321`")
        self.assertEqual([(h.kind, h.in_code) for h in hits], [("phone", False), ("phone", True), ("phone", True)])

    def test_detection_never_changes_or_returns_the_text(self) -> None:
        text = "Phone +91 98765 43210"
        found = scan_identifiers(text)
        self.assertEqual(text, "Phone +91 98765 43210")
        self.assertFalse(any("98765" in repr(f) for f in found))

    def test_email_policy_is_unchanged_by_the_new_scan(self) -> None:
        text = "mail me@northwind-synthetic-college.org or a@example.com or `b@northwind-synthetic-college.org`"
        scanned = scan_emails(text)
        self.assertEqual((scanned.redacted, scanned.kept_documentation, scanned.kept_in_code), (1, 1, 1))


# ============================================================================== converter output
class ReviewTemplateTests(Base):
    def convert(self, html: str = PHONE_PAGE, **kwargs: object):  # type: ignore[no-untyped-def]
        code, report, out = self.run_entries(mini_course(html), **kwargs)
        self.assertEqual(code, 0, report.get("failure") or report.get("refusal"))
        return report, out

    def template(self, out: Path) -> dict:  # type: ignore[type-arg]
        return json.loads((out / "review.template.json").read_text(encoding="utf-8"))

    def zip_sha(self, out: Path) -> str:
        return hashlib.sha256(next((out / "build").glob("*.zip")).read_bytes()).hexdigest()

    def test_identifiers_are_flagged_unchanged_in_the_text_and_never_copied_into_outputs(self) -> None:
        report, out = self.convert()
        body = self.bodies(out)
        for value in ("98765 43210", "123-4567", "ABCDE1234F", "123-45-6789", "4111 1111 1111 1111", "21CS1042"):
            self.assertIn(value, body, "flagged text must not be rewritten")
        self.assertNotIn("helpdesk@northwind-synthetic-college.org", body)  # the e-mail policy still redacts
        self.assertEqual(report["privacy"]["identifiersFlagged"], 7)
        for blob_name in ("conversion-report.json", "conversion-report.md", "review.template.json"):
            text = (out / blob_name).read_text(encoding="utf-8")
            for value in ("98765 43210", "ABCDE1234F", "4111 1111", "21CS1042", "helpdesk@northwind"):
                self.assertNotIn(value, text, f"{value!r} leaked into {blob_name}")
        self.assertIn("PERSONAL_IDENTIFIER_FLAGGED", {w["code"] for w in report["warnings"]})

    def test_package_carries_findings_with_lesson_locations_and_unsupported_ids(self) -> None:
        _, out = self.convert()
        meta = self.manifest(out)["extensions"]["agnohireIngestion"]
        findings = meta["privacy"]["identifierFindings"]
        self.assertEqual([f["id"] for f in findings], [f"P{n:03d}" for n in range(1, 8)])
        self.assertTrue(all(f["lessons"] for f in findings), "every finding points at the lesson that holds it")
        self.assertEqual({f["kind"] for f in findings}, {"phone", "national_id", "payment_card", "labelled_id"})
        self.assertEqual(meta["privacy"]["emailPolicy"], "redact")
        self.assertFalse(meta["privacy"]["emailOptOut"])
        self.assertEqual(meta["conversion"]["complete"], True)  # nothing unsupported in this tiny course

    def test_template_is_bound_to_the_zip_and_every_decision_is_pending(self) -> None:
        _, out = self.convert()
        t = self.template(out)
        self.assertEqual(t["package"]["sha256"], self.zip_sha(out))
        self.assertEqual((t["schemaVersion"], t["governanceVersion"]), (1, GOVERNANCE_VERSION))
        self.assertEqual(t["rights"], {"status": "pending"})  # nothing supplied, nothing invented
        self.assertEqual(t["malware"], {"status": "pending"})  # no scanner exists, none is claimed
        self.assertEqual(t["privacy"]["status"], "pending")
        self.assertTrue(t["privacy"]["findings"] and all(f["disposition"] == "pending" for f in t["privacy"]["findings"]))
        self.assertEqual(t["review"], {"status": "pending", "reviewer": None, "reviewedAt": None})
        self.assertNotIn("integrity", t)
        self.assertNotIn("approved", json.dumps(t).replace('"acknowledgedIncomplete"', ""))  # the word never appears as a value

    def test_unsupported_items_are_listed_pending_with_the_package_ids(self) -> None:
        code, report, out = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        t = self.template(out)
        meta = self.manifest(out)["extensions"]["agnohireIngestion"]
        self.assertTrue(meta["unsupported"])
        self.assertEqual([u["id"] for u in meta["unsupported"]], [u["id"] for u in t["unsupported"]])
        self.assertEqual([u["id"] for u in report["unsupported"]], [u["id"] for u in t["unsupported"]])
        self.assertTrue(all(u["disposition"] == "pending" for u in t["unsupported"]))
        self.assertFalse(meta["conversion"]["complete"])
        self.assertFalse(t["conversion"]["acknowledgedIncomplete"])
        self.assertEqual(report["output"]["reviewTemplate"], "review.template.json")

    def test_operator_rights_are_prefilled_but_never_approved(self) -> None:
        self.n += 1
        work = self.tmp / f"r{self.n}"
        work.mkdir()
        (work / "backup.mbz").write_bytes(F.mbz(mini_course("<p>plain</p>")))
        rights = work / "rights.json"
        rights.write_text(json.dumps({"licence": "CC-BY-4.0", "rightsHolder": "Synthetic Org", "grantReference": "G-1", "grantScope": "internal-only"}), encoding="utf-8")
        code, _ = cli.run(work / "backup.mbz", work / "out", "synthetic-systems-101", "SYN-101", "1.0", 1, rights)
        self.assertEqual(code, 0)
        t = self.template(work / "out")
        self.assertEqual(t["rights"]["status"], "pending")
        self.assertEqual((t["rights"]["licence"], t["rights"]["prefilledFromOperatorInput"]), ("CC-BY-4.0", True))

    def test_email_opt_out_is_recorded_in_the_package_and_template(self) -> None:
        _, out = self.convert("<p>helpdesk@northwind-synthetic-college.org</p>", email_policy="keep")
        t = self.template(out)
        meta = self.manifest(out)["extensions"]["agnohireIngestion"]["privacy"]
        self.assertEqual((t["privacy"]["emailPolicy"], t["privacy"]["emailOptOut"], t["privacy"]["optOutJustification"]), ("keep", True, ""))
        self.assertTrue(meta["emailOptOut"])
        self.assertEqual(meta["emailsKeptByPolicy"], 1)

    def test_the_converter_cannot_produce_an_approved_catalogue_review(self) -> None:
        """No review.json is ever written (the catalogue reads only that name) and the template is not approved."""
        _, out = self.convert()
        self.assertFalse((out / "review.json").exists())
        self.assertEqual(self.template(out)["review"]["status"], "pending")
        self.assertEqual(self.manifest(out)["extensions"]["agnohireIngestion"]["review"]["status"], "pending")

    def test_failed_runs_leave_no_template(self) -> None:
        from unittest import mock

        self.n += 1
        work = self.tmp / f"f{self.n}"
        work.mkdir()
        (work / "backup.mbz").write_bytes(F.mbz(mini_course("<p>x</p>")))
        with mock.patch.object(cli, "build_review_template", side_effect=RuntimeError("boom")):
            code, _ = cli.run(work / "backup.mbz", work / "out", "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual(code, 4)
        self.assertEqual(sorted(p.name for p in (work / "out").iterdir()), ["conversion-report.json", "conversion-report.md"])

    def test_template_is_deterministic(self) -> None:
        _, a = self.convert()
        _, b = self.convert()
        self.assertEqual((a / "review.template.json").read_bytes(), (b / "review.template.json").read_bytes())

    def test_converter_output_still_passes_the_package_self_check_with_the_new_metadata(self) -> None:
        report, out = self.convert()
        self.assertEqual(report["validation"]["selfCheck"], "passed")
        self.assertTrue(all(c["ok"] for c in report["integrity"]["checks"]))


# ============================================================================== the review tool and the backend gate
class ReviewToolTests(Base):
    def converted(self) -> tuple[Path, Path, dict]:  # type: ignore[type-arg]
        code, _, out = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        return out, next((out / "build").glob("*.zip")), json.loads((out / "review.template.json").read_text(encoding="utf-8"))

    def approve(self, record: dict) -> dict:  # type: ignore[type-arg]
        """What a human reviewer would do: fill every decision in (here with synthetic values)."""
        record["rights"].update(status="approved", rightsHolder="Synthetic Test Org", licence="CC-BY-4.0", grantReference="TEST-GRANT-1", grantScope="internal-only")
        record["malware"] = {"status": "clean", "scanner": {"name": "ClamAV", "version": "1.4.0"}, "scannedAt": "2026-12-06T10:00:00Z",
                             "filesScanned": 20, "infectedCount": 0, "packageSha256": record["package"]["sha256"]}
        record["privacy"]["status"] = "approved"
        for f in record["privacy"]["findings"]:
            f["disposition"] = "false_positive"
        for u in record["unsupported"]:
            u.update(disposition="accepted_limitation", note="Re-create in the LMS by hand")
        record["conversion"]["acknowledgedIncomplete"] = True
        record["review"] = {"status": "approved", "reviewer": "Reviewer One", "reviewedAt": "2026-12-06T11:00:00Z"}
        return record

    def test_seal_is_refused_for_a_stale_or_unapproved_review(self) -> None:
        out, zip_path, template = self.converted()
        review = self.tmp / "r.json"
        review.write_text(json.dumps(template), encoding="utf-8")
        with self.assertRaises(tool.Refused):  # pending: nothing to seal
            tool.seal(review, zip_path, self.tmp / "s1.json")
        approved = self.approve(json.loads(json.dumps(template)))
        approved["package"]["sha256"] = "f" * 64
        review.write_text(json.dumps(approved), encoding="utf-8")
        with self.assertRaises(tool.Refused):  # bound to another package
            tool.seal(review, zip_path, self.tmp / "s2.json")
        self.assertFalse((self.tmp / "s1.json").exists() or (self.tmp / "s2.json").exists())

    def test_seal_never_overwrites(self) -> None:
        out, zip_path, template = self.converted()
        review = self.tmp / "r.json"
        review.write_text(json.dumps(self.approve(template)), encoding="utf-8")
        target = self.tmp / "review.json"
        target.write_text("mine", encoding="utf-8")
        with self.assertRaises(tool.Refused):
            tool.seal(review, zip_path, target)
        self.assertEqual(target.read_text(encoding="utf-8"), "mine")

    def test_sealed_review_from_converter_output_is_approved_by_the_backend_gate(self) -> None:
        gate = load_backend_gate()
        out, zip_path, template = self.converted()
        review = self.tmp / "r.json"
        review.write_text(json.dumps(self.approve(template)), encoding="utf-8")
        sealed = tool.seal(review, zip_path, self.tmp / "review.json")
        self.assertEqual(sealed["integrity"]["recordSha256"], gate.seal_digest(sealed))  # tool and backend agree
        ext = json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))["extensions"]
        sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        verdict = gate.evaluate(package_sha256=sha, extensions=ext, review_present=True, review=sealed)
        # the review.json gates all pass, but review.json can no longer approve by itself: the authenticated
        # decision and the server-executed scan are still missing
        self.assertEqual({e.code for e in verdict.errors}, {"APPROVAL_MISSING", "SERVER_SCAN_MISSING"})
        self.assertEqual(verdict.status, "pending")
        self.assertTrue(all(v == "approved" for k, v in verdict.gates.items() if k not in ("scan", "approval")))
        authority = gate.Authority(
            decision={"decision": "approved", "packageSha256": sha, "reviewSha256": gate.seal_digest(sealed), "reviewerId": "x", "reviewerEmail": "r@example.org"},
            scan={"status": "clean", "packageSha256": sha, "scannerName": "clamav", "scannerVersion": "ClamAV 1.4.0", "filesScanned": 5, "infectedCount": 0},
        )
        verdict = gate.evaluate(package_sha256=sha, extensions=ext, review_present=True, review=sealed, authority=authority)
        self.assertEqual((verdict.status, verdict.errors), ("approved", ()), [e.as_dict() for e in verdict.errors])

    def test_the_unedited_template_is_not_approved_by_the_backend_gate(self) -> None:
        gate = load_backend_gate()
        out, zip_path, template = self.converted()
        ext = json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))["extensions"]
        verdict = gate.evaluate(package_sha256=hashlib.sha256(zip_path.read_bytes()).hexdigest(), extensions=ext, review_present=True, review=template)
        self.assertFalse(verdict.approved)
        self.assertEqual(set(verdict.gates.values()) - {"approved"}, {"pending"})  # nothing blocked, everything awaiting a person

    def test_editing_a_sealed_review_or_the_zip_invalidates_it(self) -> None:
        gate = load_backend_gate()
        out, zip_path, template = self.converted()
        review = self.tmp / "r.json"
        review.write_text(json.dumps(self.approve(template)), encoding="utf-8")
        sealed = tool.seal(review, zip_path, self.tmp / "review.json")
        ext = json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))["extensions"]
        sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        edited = json.loads(json.dumps(sealed))
        edited["rights"]["licence"] = "Proprietary"
        self.assertEqual(gate.evaluate(package_sha256=sha, extensions=ext, review_present=True, review=edited).status, "invalid")
        self.assertEqual(gate.evaluate(package_sha256="0" * 64, extensions=ext, review_present=True, review=sealed).status, "stale")

    def test_backend_gate_requires_every_converter_finding_to_be_reviewed(self) -> None:
        gate = load_backend_gate()
        code, _, out = self.run_entries(mini_course(PHONE_PAGE))
        self.assertEqual(code, 0)
        zip_path = next((out / "build").glob("*.zip"))
        template = json.loads((out / "review.template.json").read_text(encoding="utf-8"))
        approved = self.approve(template)
        approved["privacy"]["findings"] = approved["privacy"]["findings"][:3]  # four findings never reviewed
        review = self.tmp / "r.json"
        review.write_text(json.dumps(approved), encoding="utf-8")
        sealed = tool.seal(review, zip_path, self.tmp / "review.json")
        ext = json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))["extensions"]
        verdict = gate.evaluate(package_sha256=hashlib.sha256(zip_path.read_bytes()).hexdigest(), extensions=ext, review_present=True, review=sealed)
        self.assertFalse(verdict.approved)
        self.assertIn("FINDING_UNREVIEWED", {e.code for e in verdict.errors})


class ScannerBoundaryTests(Base):
    """The scan step fails closed. The 'ClamAV' used here is a synthetic stand-in script: these tests prove the
    plumbing (unavailable, infected, clean, impostor) and are NOT evidence that any real scan was ever run."""

    def setUp(self) -> None:
        super().setUp()
        code, _, out = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        self.zip = next((out / "build").glob("*.zip"))
        self.review = self.tmp / "review.template.json"
        self.review.write_bytes((out / "review.template.json").read_bytes())

    def fake(self, name: str, banner: str, body: str, exit_code: int) -> str:
        path = self.tmp / name
        path.write_text(f"#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo '{banner}'; exit 0; fi\ncat <<'EOF'\n{body}\nEOF\nexit {exit_code}\n", encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
        if not os.access(path, os.X_OK):
            self.skipTest("the temporary folder is mounted noexec; the stand-in scanner cannot run (a skip is not a pass)")
        return str(path)

    @unittest.skipIf(os.name == "nt", "shell stand-in scanners need a POSIX shell")
    def test_no_scanner_installed_fails_closed_and_records_nothing(self) -> None:
        out = self.tmp / "scanned.json"
        with self.assertRaises(tool.Refused) as caught:
            tool.scan(self.review, self.zip, out, "definitely-not-installed-clamscan")
        self.assertEqual(caught.exception.code, tool.EXIT_NO_SCANNER)
        self.assertFalse(out.exists())
        rc = tool.main(["scan", "--package", str(self.zip), "--review", str(self.review), "--out", str(out), "--scanner", "definitely-not-installed-clamscan"])
        self.assertEqual((rc, out.exists()), (5, False))

    @unittest.skipIf(os.name == "nt", "shell stand-in scanners need a POSIX shell")
    def test_clean_infected_failed_and_impostor_results(self) -> None:
        cases = {
            "clean": (self.fake("clam-clean", "ClamAV 1.4.0/27000/Mon", "Scanned files: 21\nInfected files: 0", 0), "clean"),
            "infected": (self.fake("clam-bad", "ClamAV 1.4.0/27000/Mon", "Scanned files: 21\nInfected files: 1", 1), "infected"),
            "garbled": (self.fake("clam-garbled", "ClamAV 1.4.0/27000/Mon", "no summary here", 0), "failed"),
            "errored": (self.fake("clam-error", "ClamAV 1.4.0/27000/Mon", "Scanned files: 0\nInfected files: 0", 2), "failed"),
        }
        for label, (exe, expected) in cases.items():
            with self.subTest(label):
                out = self.tmp / f"{label}.json"
                record = tool.scan(self.review, self.zip, out, exe)
                self.assertEqual(record["malware"]["status"], expected)
                self.assertEqual(record["malware"]["packageSha256"], hashlib.sha256(self.zip.read_bytes()).hexdigest())
                self.assertEqual(record["malware"]["scanner"], {"name": "ClamAV", "version": "1.4.0"})
        impostor = self.fake("not-clam", "SomeOtherScanner 9.9", "Scanned files: 1\nInfected files: 0", 0)
        with self.assertRaises(tool.Refused) as caught:
            tool.scan(self.review, self.zip, self.tmp / "impostor.json", impostor)
        self.assertEqual(caught.exception.code, tool.EXIT_NO_SCANNER)
        self.assertFalse((self.tmp / "impostor.json").exists())

    @unittest.skipIf(os.name == "nt", "shell stand-in scanners need a POSIX shell")
    def test_scan_voids_an_earlier_seal_and_never_overwrites(self) -> None:
        record = json.loads(self.review.read_text(encoding="utf-8"))
        record["integrity"] = {"recordSha256": "0" * 64}
        self.review.write_text(json.dumps(record), encoding="utf-8")
        exe = self.fake("clam-clean", "ClamAV 1.4.0/27000/Mon", "Scanned files: 21\nInfected files: 0", 0)
        out = self.tmp / "scanned.json"
        self.assertNotIn("integrity", tool.scan(self.review, self.zip, out, exe))
        with self.assertRaises(tool.Refused):
            tool.scan(self.review, self.zip, out, exe)  # --out exists

    def test_scan_refuses_a_review_bound_to_another_package(self) -> None:
        record = json.loads(self.review.read_text(encoding="utf-8"))
        record["package"]["sha256"] = "e" * 64
        self.review.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(tool.Refused):
            tool.scan(self.review, self.zip, self.tmp / "x.json", "clamscan")


if __name__ == "__main__":
    unittest.main()

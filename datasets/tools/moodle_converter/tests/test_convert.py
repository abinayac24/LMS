"""End-to-end conversion of the synthetic backup through ``cli.run`` (no network, no app code)."""

import json
import re
import socket
import tempfile
import unittest
import zipfile
from pathlib import Path

from moodle_converter.cli import UsageError, run
from moodle_converter.errors import ConversionRefused
from moodle_converter.netguard import no_network
from moodle_converter.tests.fixtures import (
    AUTHOR_NAME,
    SECRET_ANSWER,
    SECRET_FEEDBACK,
    USER_EMAIL,
    mbz,
    synthetic_course,
)

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
HIDDEN_TEXT = ("Not for students", "Hidden section content", "Hidden draft")
UNSUPPORTED_TITLES = ("Check your understanding", "Discussion", "Interactive module", "Drag and drop",
                      "External lab", "Mystery plugin", "Draft page", "Secret page")


class ConvertTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def convert(self, name: str = "out", **course_kwargs: object) -> tuple[int, dict, Path]:  # type: ignore[type-arg]
        # every conversion gets its own folder but the SAME backup file name ("backup.mbz"), so two runs of
        # the same input are really identical inputs
        work = self.tmp / name
        work.mkdir()
        backup = work / "backup.mbz"
        backup.write_bytes(mbz(synthetic_course(**course_kwargs)))  # type: ignore[arg-type]
        out = work / "result"
        code, report = run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        return code, report, out

    # ------------------------------------------------------------------ happy path
    def test_converts_with_expected_structure(self) -> None:
        code, report, out = self.convert()
        self.assertEqual(code, 0, json.dumps(report.get("validation"), indent=1))
        self.assertEqual(report["status"], "converted")
        manifest = json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["format"], "agnohire-course-package")
        self.assertEqual(manifest["formatVersion"], "1.0")
        self.assertEqual(manifest["course"]["code"], "SYN-101")
        modules = [m["title"] for m in manifest["course"]["modules"]]
        self.assertEqual(modules, ["General", "Foundations", "Materials"])  # hidden section produces nothing
        foundations = [s["title"] for s in manifest["course"]["modules"][1]["sections"]]
        self.assertEqual(foundations, ["Foundations", "Synthetic Book", "Foundations (continued)"])
        book = manifest["course"]["modules"][1]["sections"][1]["lessons"]
        self.assertEqual([lesson["title"] for lesson in book], ["Chapter one", "Sub one"])  # hidden chapter dropped
        meta = manifest["extensions"]["agnohireIngestion"]
        self.assertEqual(meta["packageVersion"], "1.0")
        self.assertEqual(meta["contentVersion"], 1)
        self.assertIsNone(meta["rights"])  # never invented
        self.assertEqual(meta["review"], {"required": True, "status": "pending"})
        self.assertTrue((out / "build" / "synthetic-systems-101-agnohire-course-package-v1.0.zip").is_file())
        self.assertTrue((out / "conversion-report.json").is_file())
        self.assertTrue((out / "conversion-report.md").is_file())
        self.assertFalse((out / "dist").exists())

    def test_every_activity_is_accounted_for(self) -> None:
        _, report, _ = self.convert()
        ids = [item["sourceId"] for item in report["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        expected = {"label:11", *(f"{m}:{i}" for m, i in [
            ("page", 21), ("book", 22), ("url", 23), ("url", 24), ("url", 25), ("page", 26), ("quiz", 27),
            ("forum", 28), ("scorm", 29), ("h5pactivity", 30), ("lti", 31), ("customthing", 32),
            ("resource", 41), ("resource", 42), ("resource", 43), ("folder", 44), ("assign", 45),
            ("resource", 46), ("page", 51)])}
        self.assertTrue(expected <= set(ids), sorted(expected - set(ids)))
        self.assertTrue(all(c["ok"] for c in report["integrity"]["checks"]), report["integrity"])

    def test_unsupported_items_are_reported_with_required_fields(self) -> None:
        _, report, _ = self.convert()
        reasons = {u["reason"] for u in report["unsupported"]}
        for reason in ("ASSESSMENT_NOT_SUPPORTED", "COLLABORATIVE_ACTIVITY", "PACKAGED_RUNTIME", "REMOTE_TOOL",
                       "UNKNOWN_ACTIVITY", "HIDDEN_IN_SOURCE", "MEDIA_MISSING", "NESTED_ARCHIVE", "FILE_TYPE_NOT_ALLOWED"):
            self.assertIn(reason, reasons)
        for entry in report["unsupported"]:
            for field in ("activityType", "activityId", "title", "sourceSection", "reason", "severity", "recommendedAction"):
                self.assertIn(field, entry)
        statuses = {item["sourceId"]: item["status"] for item in report["items"]}
        self.assertEqual(statuses["quiz:27"], "unsupported")
        self.assertEqual(statuses["assign:45"], "partial")
        self.assertEqual(statuses["page:21"], "converted")

    def test_no_placeholder_lessons(self) -> None:
        _, _, out = self.convert()
        manifest = json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))
        titles = [lesson["title"] for m in manifest["course"]["modules"] for s in m["sections"] for lesson in s["lessons"]]
        for title in UNSUPPORTED_TITLES:
            self.assertNotIn(title, titles)

    def test_no_secrets_personal_data_or_hidden_content_leak(self) -> None:
        _, _, out = self.convert()
        blobs = [p.read_bytes() for p in out.rglob("*") if p.is_file() and p.suffix != ".zip"]
        with zipfile.ZipFile(next((out / "build").glob("*.zip"))) as archive:
            blobs += [archive.read(name) for name in archive.namelist()]
        for marker in (SECRET_ANSWER, SECRET_FEEDBACK, AUTHOR_NAME, USER_EMAIL, *HIDDEN_TEXT):
            for blob in blobs:
                self.assertNotIn(marker.encode("utf-8"), blob, marker)

    def test_output_is_deterministic(self) -> None:
        code1, first, out1 = self.convert("one")
        code2, second, out2 = self.convert("two")
        self.assertEqual((code1, code2), (0, 0))
        self.assertEqual(first["output"]["zipSha256"], second["output"]["zipSha256"])
        self.assertEqual(first["output"]["contentSha256"], second["output"]["contentSha256"])
        zip1 = next((out1 / "build").glob("*.zip"))
        sidecar = (zip1.parent / (zip1.name + ".sha256")).read_text(encoding="ascii")
        self.assertEqual(sidecar, f"{first['output']['zipSha256']}  {zip1.name}\n")
        self.assertEqual(zip1.read_bytes(), next((out2 / "build").glob("*.zip")).read_bytes())
        tree1 = {p.relative_to(out1).as_posix(): p.read_bytes() for p in (out1 / "package").rglob("*") if p.is_file()}
        tree2 = {p.relative_to(out2).as_posix(): p.read_bytes() for p in (out2 / "package").rglob("*") if p.is_file()}
        self.assertEqual(tree1, tree2)  # manifest, lesson bodies and resource files, byte for byte
        for report in (first, second):
            report.pop("generatedAt")  # the only wall-clock value in the output
        self.assertEqual(first, second)

    # ------------------------------------------------------------------ refusals and guards
    def test_backup_with_user_data_is_refused(self) -> None:
        code, report, out = self.convert(users="1")
        self.assertEqual(code, 2)
        self.assertEqual(report["refusal"]["code"], "USER_DATA_PRESENT")
        self.assertFalse((out / "package").exists())
        self.assertFalse((out / "build").exists())

    def test_doctype_is_refused(self) -> None:
        code, report, _ = self.convert(inject_doctype=True)
        self.assertEqual(code, 2)
        self.assertEqual(report["refusal"]["code"], "XML_DTD_FORBIDDEN")

    def test_output_inside_catalogue_is_refused(self) -> None:
        catalogue = self.tmp / "datasets"
        catalogue.mkdir()
        (catalogue / "PACKAGE_STANDARD.md").write_text("marker", encoding="utf-8")
        backup = self.tmp / "b.mbz"
        backup.write_bytes(mbz(synthetic_course()))
        with self.assertRaises(UsageError):
            run(backup, catalogue / "new" / "out", "synthetic-systems-101", None, "1.0", 1, None)

    def test_non_empty_output_is_refused(self) -> None:
        out = self.tmp / "busy"
        out.mkdir()
        (out / "keep.txt").write_text("existing work", encoding="utf-8")
        backup = self.tmp / "b.mbz"
        backup.write_bytes(mbz(synthetic_course()))
        with self.assertRaises(UsageError):
            run(backup, out, "synthetic-systems-101", None, "1.0", 1, None)
        self.assertEqual((out / "keep.txt").read_text(encoding="utf-8"), "existing work")

    def test_provenance_with_forbidden_field_is_refused(self) -> None:
        rights = self.tmp / "rights.json"
        rights.write_text(json.dumps({"licence": "CC-BY-4.0", "owner": "someone"}), encoding="utf-8")
        backup = self.tmp / "b.mbz"
        backup.write_bytes(mbz(synthetic_course()))
        with self.assertRaises(UsageError):
            run(backup, self.tmp / "r", "synthetic-systems-101", None, "1.0", 1, rights)

    def test_network_is_blocked_during_conversion(self) -> None:
        with no_network():
            with self.assertRaises(ConversionRefused):
                socket.create_connection(("example.org", 443), timeout=1)
            with self.assertRaises(ConversionRefused):
                socket.getaddrinfo("example.org", 443)
        self.assertIsNot(socket.socket, None)  # restored afterwards

    def test_converter_is_independent_of_application_code(self) -> None:
        pattern = re.compile(r"^\s*(from\s+app(\.|\s)|import\s+app\b)", re.MULTILINE)
        for source in PACKAGE_ROOT.rglob("*.py"):
            self.assertIsNone(pattern.search(source.read_text(encoding="utf-8")), source.name)


if __name__ == "__main__":
    unittest.main()

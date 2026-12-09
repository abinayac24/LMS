"""Phase 1.1 regression tests: security hardening, privacy, accounting, failure recovery, CLI exit codes.

Synthetic data only. Nothing here touches the network, a database or any file outside a temp folder.
"""

import contextlib
import gzip
import io
import json
import struct
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from moodle_converter import cli, pack, privacy
from moodle_converter.archive import extract, normalize_member_name
from moodle_converter.errors import ConversionRefused
from moodle_converter.limits import Limits
from moodle_converter.netguard import no_network
from moodle_converter.tests import fixtures as F
from moodle_converter.xmlsafe import parse_xml

PERSON = "lecturer@northwind-synthetic-college.org"  # invented domain; not reserved, so the policy treats it as personal
SECRET_BACKUP_NAME = "northwind-synthetic-college-cs101-backup.mbz"


def mini_course(html: str, *, title: str = "Lesson", intro: str = "") -> dict[str, bytes]:
    b = F.CourseBuilder()
    b.section(1, 0, "Intro", [11, 12])
    b.activity(11, 1, "page", title, F._page(title, html, intro))
    b.activity(12, 1, "page", "Filler", F._page("Filler", "<p>filler text</p>"))
    return b.build()


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.n = 0
        self.stage_before = set(Path(tempfile.gettempdir()).glob("mbz-stage-*"))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_entries(self, entries: dict[str, bytes], name: str = "backup.mbz", **kwargs: object) -> tuple[int, dict, Path]:  # type: ignore[type-arg]
        self.n += 1
        work = self.tmp / f"w{self.n}"
        work.mkdir()
        backup = work / name
        backup.write_bytes(F.mbz(entries))
        out = work / "out"
        code, report = cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None, **kwargs)  # type: ignore[arg-type]
        return code, report, out

    def manifest(self, out: Path) -> dict:  # type: ignore[type-arg]
        return json.loads((out / "package" / "manifest.json").read_text(encoding="utf-8"))

    def everything(self, out: Path) -> bytes:
        """Every byte the run left behind: files, plus the contents of any ZIP."""
        blobs = []
        for path in sorted(out.rglob("*")):
            if path.is_file():
                blobs.append(path.read_bytes())
                if path.suffix == ".zip":
                    with zipfile.ZipFile(path) as archive:
                        blobs += [archive.read(n) for n in archive.namelist()]
        return b"\n".join(blobs)

    def bodies(self, out: Path) -> str:
        return "\n".join(p.read_text(encoding="utf-8") for p in sorted((out / "package").rglob("*.md")))

    def assertNoStageLeftovers(self) -> None:  # noqa: N802
        self.assertEqual(set(Path(tempfile.gettempdir()).glob("mbz-stage-*")), self.stage_before)

    def assertNoPackageArtifacts(self, out: Path) -> None:  # noqa: N802
        self.assertFalse((out / "package").exists())
        self.assertFalse((out / "build").exists())
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["conversion-report.json", "conversion-report.md"])


# ====================================================================================== archive hardening
class ArchiveHardeningTests(Base):
    def refused(self, data: bytes, limits: Limits | None = None) -> str:
        self.n += 1
        path = self.tmp / f"a{self.n}.mbz"
        path.write_bytes(data)
        with self.assertRaises(ConversionRefused) as caught:
            extract(path, self.tmp / f"x{self.n}", limits or Limits())
        return caught.exception.code

    def test_deflate_bomb_with_default_limits(self) -> None:
        data = F.zip_bytes([("zeros.xml", b"\x00" * (24 * 1024 * 1024), 0o100644)])
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(archive.infolist()[0].compress_type, zipfile.ZIP_DEFLATED)
        self.assertEqual(self.refused(data), "COMPRESSION_RATIO")

    def test_deflate_bomb_spread_over_many_entries(self) -> None:
        data = F.zip_bytes([(f"f{i}.xml", b"\x00" * 100_000, 0o100644) for i in range(200)])
        self.assertEqual(self.refused(data, Limits(ratio_slack=0)), "COMPRESSION_RATIO")

    def test_encrypted_zip_entry(self) -> None:
        data = bytearray(F.zip_bytes([("a.xml", b"<a/>", 0o100644)]))
        for signature, offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):  # local header flags, central directory flags
            at = data.find(signature)
            struct.pack_into("<H", data, at + offset, struct.unpack_from("<H", data, at + offset)[0] | 0x1)
        self.assertEqual(self.refused(bytes(data)), "ENCRYPTED_ENTRY")

    def test_unsupported_compression_methods(self) -> None:
        for method in (zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
            with self.subTest(method=method):
                data = F.zip_bytes([("a.xml", b"<a/>", 0o100644)], compress=method)
                self.assertEqual(self.refused(data), "UNSUPPORTED_COMPRESSION")

    def test_zip_size_inconsistencies(self) -> None:
        payload = b"<a>" + b"y" * 5000 + b"</a>"
        for label, declared in (("understated", 100), ("overstated", 10_000_000)):
            with self.subTest(label):
                data = bytearray(F.zip_bytes([("a.xml", payload, 0o100644)]))
                struct.pack_into("<I", data, data.find(b"PK\x01\x02") + 24, declared)  # central directory size
                self.n += 1
                path = self.tmp / f"s{self.n}.mbz"
                path.write_bytes(bytes(data))
                with self.assertRaises(ConversionRefused):  # any refusal; never a silent short or padded file
                    extract(path, self.tmp / f"sx{self.n}", Limits())

    def test_trailing_dot_and_windows_aliases(self) -> None:
        for name in ("a.", "dir./x.xml", "x.xml.", "con", "CON.txt", "aux.xml", "nul", "com1.xml", "lpt9.", "a b.xml", "a:b.xml", "a~1.xml"):
            with self.subTest(name=name), self.assertRaises(ConversionRefused) as caught:
                normalize_member_name(name, Limits())
            self.assertIn(caught.exception.code, ("UNSAFE_FILENAME", "UNSAFE_PATH", "PATH_ABSOLUTE"))  # "a:b" is a drive-style path
        for name in ("a.xml", "files/ab/abcdef", "sections/section_1/section.xml", ".ARCHIVE_INDEX", "a.b.c"):
            self.assertEqual(normalize_member_name(name, Limits()), name)
        self.assertEqual(self.refused(F.tar_gz([("a.", b"x", "file")])), "UNSAFE_FILENAME")
        self.assertEqual(self.refused(F.zip_bytes([("b./x.xml", b"x", 0o100644)])), "UNSAFE_FILENAME")

    def test_sparse_tar_member_is_refused_before_it_can_expand(self) -> None:
        """A GNU sparse member declares a huge real size but stores almost nothing; it must be refused by type."""
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as archive:
            info = tarfile.TarInfo("GNUSparseFile.0/data.xml")
            payload = b"1\n0\n4\n".ljust(512, b"\x00") + b"abcd"  # GNU sparse 1.0 map + 4 data bytes
            info.size = len(payload)
            info.pax_headers = {"GNU.sparse.major": "1", "GNU.sparse.minor": "0", "GNU.sparse.name": "data.xml",
                                "GNU.sparse.realsize": str(10_000_000_000)}
            archive.addfile(info, io.BytesIO(payload))
        self.assertEqual(self.refused(gzip.compress(raw.getvalue())), "ENTRY_TYPE_FORBIDDEN")
        self.assertEqual(list(self.tmp.glob("x*/*")), [])  # nothing was written

    def test_nested_archive_as_resource_is_reported_not_opened(self) -> None:
        code, report, out = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        self.assertIn("NESTED_ARCHIVE", {u["reason"] for u in report["unsupported"]})


# ====================================================================================== XML hardening
class XmlFalsePositiveTests(unittest.TestCase):
    def refused(self, data: bytes) -> str | None:
        try:
            parse_xml(data, "t.xml", Limits())
        except ConversionRefused as exc:
            return exc.code
        return None

    def test_marker_text_inside_cdata_or_comment_is_accepted(self) -> None:
        self.assertIsNone(self.refused(b"<a><![CDATA[how to write <!DOCTYPE html> and <!ENTITY x>]]></a>"))
        self.assertIsNone(self.refused(b"<a><!-- <!DOCTYPE html> --><b>x</b></a>"))

    def test_real_dtd_is_still_refused_even_when_cdata_also_holds_the_marker(self) -> None:
        for doc in (
            b'<!DOCTYPE a [<!ENTITY x "y">]><a><![CDATA[<!DOCTYPE z>]]>&x;</a>',
            b'<?xml version="1.0"?><!DOCTYPE a SYSTEM "http://example.invalid/a.dtd"><a/>',
            b'<!DOCTYPE a [<!ENTITY % p "x"> %p;]><a/>',
            b"<!-- c --><!DOCTYPE a><a/>",
            b'<!DOCTYPE a [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]><a>&b;</a>',
            b'<!DocType a><a/>',  # not valid XML, still refused
        ):
            with self.subTest(doc=doc[:40]):
                self.assertEqual(self.refused(doc), "XML_DTD_FORBIDDEN")

    def test_marker_in_a_malformed_document_is_still_refused(self) -> None:
        self.assertEqual(self.refused(b"<a><![CDATA[<!DOCTYPE x>]]><b></a>"), "XML_DTD_FORBIDDEN")


# ====================================================================================== privacy
class PrivacyTests(Base):
    def test_plain_text_email_is_redacted_from_body_title_and_description(self) -> None:
        html = f"<p>Contact {PERSON} or ada_lovelace@northwind-synthetic-college.org for help.</p>"
        code, report, out = self.run_entries(mini_course(html, title=f"Ask {PERSON}", intro=f"<p>Mail {PERSON}</p>"))
        self.assertEqual(code, 0)
        everything = self.everything(out)
        for fragment in (PERSON, "lecturer@", "lovelace", "ada_lovelace", "ada\\_lovelace"):
            self.assertNotIn(fragment.encode(), everything, fragment)
        self.assertIn(privacy.REDACTION, self.bodies(out))
        self.assertGreaterEqual(report["privacy"]["emailsRedacted"], 4)
        self.assertIn("PERSONAL_EMAIL_REDACTED", {w["code"] for w in report["warnings"]})

    def test_documentation_domains_and_code_are_kept_and_counted(self) -> None:
        html = ("<p>Write to student@example.com or admin@mail.example.org.</p>"
                f"<pre>send_to(\"{PERSON}\")</pre><p>Inline <code>dev@northwind-synthetic-college.org</code> too.</p>")
        code, report, out = self.run_entries(mini_course(html))
        self.assertEqual(code, 0)
        body = self.bodies(out)
        self.assertIn("student@example.com", body)
        self.assertIn("admin@mail.example.org", body)
        self.assertIn(f'send_to("{PERSON}")', body)  # code is never rewritten
        self.assertIn("`dev@northwind-synthetic-college.org`", body)
        self.assertEqual(report["privacy"]["emailsRedacted"], 0)
        self.assertEqual(report["privacy"]["emailsKeptDocumentationDomain"], 2)
        self.assertEqual(report["privacy"]["emailsKeptInCode"], 2)
        self.assertIn("EMAIL_IN_CODE_KEPT", {w["code"] for w in report["warnings"]})

    def test_keep_policy_is_explicit_and_still_reported(self) -> None:
        code, report, out = self.run_entries(mini_course(f"<p>Mail {PERSON}</p>"), email_policy="keep")
        self.assertEqual(code, 0)
        self.assertIn(PERSON, self.bodies(out))
        self.assertEqual(report["privacy"]["emailPolicy"], "keep")
        self.assertEqual(report["privacy"]["emailsKeptByPolicy"], 1)
        self.assertIn("PERSONAL_EMAIL_KEPT", {w["code"] for w in report["warnings"]})
        self.assertNotIn(PERSON, json.dumps(report))  # the address itself is never copied into the report

    def test_report_contains_counts_never_addresses_or_names(self) -> None:
        code, report, out = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        text = json.dumps(report) + (out / "conversion-report.md").read_text(encoding="utf-8")
        for marker in (F.USER_EMAIL, F.AUTHOR_NAME, F.SECRET_ANSWER, F.SECRET_FEEDBACK):
            self.assertNotIn(marker, text)
        self.assertTrue(report["files"]["authorNamesWithheld"])

    def test_backup_file_name_is_not_recorded_anywhere(self) -> None:
        code, report, out = self.run_entries(F.synthetic_course(), name=SECRET_BACKUP_NAME)
        self.assertEqual(code, 0)
        everything = self.everything(out)
        for fragment in (SECRET_BACKUP_NAME, "northwind", "cs101-backup"):
            self.assertNotIn(fragment.encode(), everything, fragment)
        manifest = self.manifest(out)
        source = manifest["extensions"]["agnohireIngestion"]["source"]
        self.assertTrue(source["reference"].startswith("backup-"))
        self.assertEqual(source["id"], f"mbz-sha256:{report['source']['sha256']}")
        self.assertNotIn("fileName", report["source"])

    def test_same_content_under_different_file_names_gives_identical_zip(self) -> None:
        _, first, out1 = self.run_entries(F.synthetic_course(), name="one.mbz")
        _, second, out2 = self.run_entries(F.synthetic_course(), name="a-completely-different-name.mbz")
        self.assertEqual(first["output"]["zipSha256"], second["output"]["zipSha256"])

    def test_policy_unit_rules(self) -> None:
        scan = privacy.scan_emails(f"a {PERSON} b `c@northwind-synthetic-college.org`\n\n```\nd@northwind-synthetic-college.org\n```\n")
        self.assertEqual((scan.redacted, scan.kept_in_code), (1, 2))
        self.assertNotIn(PERSON, scan.text)
        self.assertEqual(privacy.scan_emails("no address here, 1 @ 2").text, "no address here, 1 @ 2")
        for domain in ("example.com", "mail.example.net", "x.invalid", "school.test", "a.example", "localhost"):
            self.assertTrue(privacy.is_documentation_domain(domain), domain)
        for domain in ("gmail.com", "northwind-synthetic-college.org", "notexample.com"):
            self.assertFalse(privacy.is_documentation_domain(domain), domain)


# ====================================================================================== user-data detection
class UserDataFileTests(Base):
    USER_FILES = {
        "activities/page_21/grades.xml": b'<?xml version="1.0"?><activity_gradebook><grade_grades><grade_grade><userid>2</userid></grade_grade></grade_grades></activity_gradebook>',
        "activities/page_21/logs.xml": b'<?xml version="1.0"?><logs><log><userid>2</userid></log></logs>',
        "activities/page_21/comments.xml": b'<?xml version="1.0"?><comments><comment><userid>2</userid></comment></comments>',
        "activities/page_21/completion.xml": b'<?xml version="1.0"?><completions><completion><userid>2</userid></completion></completions>',
        "course/completion.xml": b'<?xml version="1.0"?><course_completion><completion><userid>2</userid></completion></course_completion>',
        "gradebook.xml": b'<?xml version="1.0"?><gradebook><grade_items><grade_item><grade_grades><grade_grade><userid>2</userid></grade_grade></grade_grades></grade_item></grade_items></gradebook>',
        "grade_history.xml": b'<?xml version="1.0"?><grade_history><grade_grades><grade_grade><userid>2</userid></grade_grade></grade_grades></grade_history>',
        "badges.xml": b'<?xml version="1.0"?><badges><badge><issued><userid>2</userid></issued></badge></badges>',
        "groups.xml": b'<?xml version="1.0"?><groups><group><members><member><userid>2</userid></member></members></group></groups>',
        "activities/page_21/inforef.xml": b'<?xml version="1.0"?><inforef><userref><user><id>2</id></user></userref></inforef>',
    }
    SKELETONS = {
        "activities/page_21/grades.xml": b'<?xml version="1.0"?><activity_gradebook><grade_items></grade_items><grade_grades></grade_grades></activity_gradebook>',
        "activities/page_21/logs.xml": b'<?xml version="1.0"?><logs></logs>',
        "course/completion.xml": b'<?xml version="1.0"?><course_completion></course_completion>',
        "groups.xml": b'<?xml version="1.0"?><groups><groupings></groupings></groups>',
        "gradebook.xml": b'<?xml version="1.0"?><gradebook><grade_items></grade_items><grade_letters></grade_letters></gradebook>',
    }

    def test_records_in_user_files_are_refused_and_the_file_is_named(self) -> None:
        for name, content in self.USER_FILES.items():
            with self.subTest(name=name):
                entries = F.synthetic_course()
                entries[name] = content
                code, report, out = self.run_entries(entries)
                self.assertEqual(code, 2)
                self.assertEqual(report["refusal"]["code"], "USER_DATA_PRESENT")
                self.assertIn(name, report["refusal"]["where"])
                self.assertNoPackageArtifacts(out)
                self.assertNotIn(b"learner", self.everything(out))

    def test_empty_skeleton_files_are_not_user_data(self) -> None:
        entries = F.synthetic_course()
        entries.update(self.SKELETONS)
        code, _, out = self.run_entries(entries)
        self.assertEqual(code, 0)
        self.assertTrue((out / "build").is_dir())

    def test_all_offending_files_are_listed(self) -> None:
        entries = F.synthetic_course()
        entries["activities/page_21/logs.xml"] = self.USER_FILES["activities/page_21/logs.xml"]
        entries["badges.xml"] = self.USER_FILES["badges.xml"]
        _, report, _ = self.run_entries(entries)
        self.assertIn("badges.xml", report["refusal"]["where"])
        self.assertIn("activities/page_21/logs.xml", report["refusal"]["where"])
        self.assertIn("2 file(s)", report["refusal"]["message"])

    def test_malformed_user_file_refuses_the_backup(self) -> None:
        entries = F.synthetic_course()
        entries["logs.xml"] = b"<logs><log></logs>"
        code, report, _ = self.run_entries(entries)
        self.assertEqual((code, report["refusal"]["code"]), (2, "XML_MALFORMED"))


# ====================================================================================== accounting
class AccountingTests(Base):
    def items(self, report: dict) -> dict:  # type: ignore[type-arg]
        return {i["sourceId"]: i for i in report["items"]}

    def test_item_that_lost_a_file_is_partial_not_converted(self) -> None:
        code, report, _ = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        folder = self.items(report)["folder:44"]
        self.assertEqual(folder["status"], "partial")  # script.sh was refused
        self.assertTrue(any("FILE_TYPE_NOT_ALLOWED" in loss for loss in folder["losses"]))
        self.assertEqual(self.items(report)["assign:45"]["status"], "partial")
        self.assertEqual(self.items(report)["page:21"]["status"], "converted")  # scripts and mailto are not learner content
        self.assertEqual(self.items(report)["book:22"]["status"], "converted")  # a hidden chapter is excluded on purpose
        self.assertTrue(any("hidden chapter" in n for n in self.items(report)["book:22"]["notes"]))

    def test_counts_match_the_item_statuses(self) -> None:
        _, report, _ = self.run_entries(F.synthetic_course())
        by_status = {s: sum(1 for i in report["items"] if i["status"] == s) for s in ("converted", "partial", "unsupported")}
        totals = {s: sum(c[s] for c in report["counts"]["byType"].values()) for s in by_status}
        self.assertEqual(by_status, totals)
        self.assertEqual({k: report["completeness"][k] for k in by_status}, by_status)
        self.assertFalse(report["completeness"]["complete"])
        self.assertIn("NOT complete", report["completeness"]["statement"])

    def test_clean_course_is_complete(self) -> None:
        code, report, out = self.run_entries(mini_course("<p>Plain text.</p>"))
        self.assertEqual(code, 0)
        self.assertTrue(report["completeness"]["complete"], report["completeness"])
        self.assertEqual(report["counts"]["unsupportedEntries"], 0)
        self.assertIn("COMPLETE", (out / "conversion-report.md").read_text(encoding="utf-8"))

    def test_missing_files_index_is_a_structural_error_and_nothing_is_called_complete(self) -> None:
        entries = F.synthetic_course()
        entries.pop("files.xml")
        code, report, out = self.run_entries(entries)
        self.assertEqual(code, 0)
        issue = report["completeness"]["structureIssues"][0]
        self.assertEqual((issue["code"], issue["severity"]), ("FILES_INDEX_MISSING", "error"))
        self.assertFalse(report["completeness"]["complete"])
        self.assertIn("FILES_INDEX_MISSING", {w["code"] for w in report["warnings"]})
        items = self.items(report)
        self.assertEqual(items["page:21"]["status"], "partial")  # its image is gone
        self.assertTrue(any("MEDIA_MISSING" in loss for loss in items["page:21"]["losses"]))
        self.assertEqual(items["resource:41"]["status"], "unsupported")
        self.assertTrue(all(u["reason"] == "MEDIA_MISSING" for u in report["unsupported"] if u["activityType"] in ("embedded_file", "folder_file")))
        md = (out / "conversion-report.md").read_text(encoding="utf-8")
        self.assertIn("INCOMPLETE", md)
        self.assertIn("FILES_INDEX_MISSING", md)

    def test_backup_made_without_files_is_reported_as_such(self) -> None:
        entries = F.synthetic_course()
        entries.pop("files.xml")
        entries["moodle_backup.xml"] = entries["moodle_backup.xml"].replace(b"<include_files>1</include_files>", b"<include_files>0</include_files>")
        _, report, _ = self.run_entries(entries)
        self.assertEqual(report["completeness"]["structureIssues"][0]["code"], "FILES_NOT_INCLUDED")

    def test_every_missing_resource_and_reference_is_reported(self) -> None:
        html = ('<p>Intro</p><img src="@@PLUGINFILE@@/nope.png" alt="gone"><a href="@@PLUGINFILE@@/nope.pdf">lost doc</a>'
                '<a href="$@PAGEVIEWBYID*99@$">internal</a><img src="data:image/png;base64,AAAA" alt="inline">')
        code, report, out = self.run_entries(mini_course(html))
        self.assertEqual(code, 0)
        item = self.items(report)["page:11"]
        self.assertEqual(item["status"], "partial")
        missing = [u for u in report["unsupported"] if u["reason"] == "MEDIA_MISSING"]
        self.assertEqual(len(missing), 2)  # the image and the linked file
        losses = " ".join(item["losses"])
        self.assertIn("MEDIA_MISSING", losses)
        self.assertIn("INTERNAL_LINK_REMOVED", losses)
        self.assertIn("IMAGE_DATA_URI_DROPPED", losses)
        body = self.bodies(out)
        self.assertNotIn("nope.png", body)
        self.assertNotIn("$@", body)

    def test_resource_with_extra_files_is_partial(self) -> None:
        b = F.CourseBuilder()
        b.section(1, 0, "Intro", [11])
        ctx = b.activity(11, 1, "resource", "Two files", F._simple("resource", "Two files"))
        b.file(ctx, "mod_resource", "content", 0, "main.pdf", F.PDF, sortorder=1)
        b.file(ctx, "mod_resource", "content", 0, "other.pdf", F.PDF + b"% other")
        _, report, _ = self.run_entries(b.build())
        self.assertEqual(self.items(report)["resource:11"]["status"], "partial")

    def test_course_summary_files_dropped_make_the_course_incomplete(self) -> None:
        entries = mini_course("<p>x</p>")
        entries["course/course.xml"] = entries["course/course.xml"].replace(b"An invented course", b"&lt;img src=&quot;@@PLUGINFILE@@/c.png&quot;&gt; An invented course")
        _, report, _ = self.run_entries(entries)
        codes = {i["code"] for i in report["completeness"]["structureIssues"]}
        self.assertIn("COURSE_SUMMARY_FILES_DROPPED", codes)
        self.assertFalse(report["completeness"]["complete"])

    def test_unsupported_ids_are_not_redundant(self) -> None:
        _, report, _ = self.run_entries(F.synthetic_course())
        for u in report["unsupported"]:
            self.assertFalse(u["activityId"].startswith(u["activityType"] + ":"), u)
        quiz = next(u for u in report["unsupported"] if u["activityType"] == "quiz")
        self.assertEqual(quiz["activityId"], "27")
        self.assertIn("quiz:27", self.items(report))  # the item id keeps the type prefix


# ====================================================================================== failure recovery
class FailureRecoveryTests(Base):
    def converted_backup(self) -> tuple[Path, Path]:
        self.n += 1
        work = self.tmp / f"f{self.n}"
        work.mkdir()
        backup = work / "backup.mbz"
        backup.write_bytes(F.mbz(F.synthetic_course()))
        return backup, work / "out"

    def test_failed_self_check_leaves_only_a_report(self) -> None:
        backup, out = self.converted_backup()
        with mock.patch.object(cli, "check_package", return_value=["injected problem"]):
            code, report = cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual((code, report["status"]), (3, "failed_validation"))
        self.assertFalse(report["published"])
        self.assertEqual(report["validation"]["problems"], ["injected problem"])
        self.assertNoPackageArtifacts(out)
        self.assertNoStageLeftovers()

    def test_failed_zip_verification_leaves_no_zip(self) -> None:
        backup, out = self.converted_backup()
        failing = [{"name": "injected integrity failure", "ok": False, "detail": ""}]
        with mock.patch.object(cli, "verify", return_value=failing):
            code, report = cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual((code, report["status"]), (3, "failed_validation"))
        self.assertNoPackageArtifacts(out)
        self.assertNoStageLeftovers()

    def test_published_copy_that_fails_verification_is_removed_again(self) -> None:
        backup, out = self.converted_backup()
        real = cli.verify
        calls = []

        def verify(*args: object, **kwargs: object) -> list[dict]:  # type: ignore[type-arg]
            calls.append(1)
            result = real(*args, **kwargs)  # type: ignore[arg-type]
            return result if len(calls) == 1 else [{"name": "injected", "ok": False, "detail": ""}]

        with mock.patch.object(cli, "verify", side_effect=verify):
            code, report = cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual((code, report["status"], len(calls)), (3, "failed_validation", 2))
        self.assertFalse(report["published"])
        self.assertNoPackageArtifacts(out)

    def test_unexpected_exception_gives_a_report_exit_4_and_no_artifacts(self) -> None:
        backup, out = self.converted_backup()
        with mock.patch.object(cli, "build_zip", side_effect=RuntimeError("secret internal detail /home/x")):
            code, report = cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual((code, report["status"]), (4, "error"))
        self.assertEqual(report["error"]["code"], "INTERNAL_ERROR")
        self.assertEqual(report["error"]["exception"], "RuntimeError")
        self.assertNotIn("secret internal detail", json.dumps(report))  # no message or path leaks into the report
        self.assertNotIn("output", report)
        self.assertNoPackageArtifacts(out)
        self.assertNoStageLeftovers()
        self.assertIn("Failed", (out / "conversion-report.md").read_text(encoding="utf-8"))

    def test_exception_while_extracting_or_converting_is_contained(self) -> None:
        for target in ("extract", "read_backup", "convert", "emit"):
            with self.subTest(target=target):
                backup, out = self.converted_backup()
                with mock.patch.object(cli, target, side_effect=OSError("disk trouble")):
                    code, report = cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
                self.assertEqual((code, report["status"]), (4, "error"))
                self.assertNoPackageArtifacts(out)
                self.assertNoStageLeftovers()

    def test_failure_while_publishing_removes_what_was_copied(self) -> None:
        backup, out = self.converted_backup()
        real = cli.shutil.copytree
        calls = []

        def copytree(src: object, dst: object, *a: object, **k: object) -> object:
            # shutil.copytree recurses through the module attribute, so count only the two top-level publishes
            if Path(str(dst)).parent == out:
                calls.append(dst)
                if len(calls) == 2:
                    raise OSError("disk full")
            return real(src, dst, *a, **k)  # type: ignore[arg-type]

        with mock.patch.object(cli.shutil, "copytree", side_effect=copytree):
            code, report = cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual((code, report["status"], len(calls)), (4, "error", 2))
        self.assertNoPackageArtifacts(out)

    def test_existing_user_files_are_never_overwritten_or_deleted(self) -> None:
        backup, out = self.converted_backup()
        out.mkdir()
        (out / "keep.txt").write_text("mine", encoding="utf-8")
        with self.assertRaises(cli.UsageError):
            cli.run(backup, out, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual([p.name for p in out.iterdir()], ["keep.txt"])
        # an EMPTY pre-existing folder is fine, and a failure afterwards removes only what the run created
        empty = self.tmp / "empty"
        empty.mkdir()
        with mock.patch.object(cli, "build_zip", side_effect=RuntimeError("x")):
            code, _ = cli.run(backup, empty, "synthetic-systems-101", "SYN-101", "1.0", 1, None)
        self.assertEqual(code, 4)
        self.assertTrue(empty.is_dir())
        self.assertEqual(sorted(p.name for p in empty.iterdir()), ["conversion-report.json", "conversion-report.md"])

    def test_refusal_leaves_a_report_and_no_artifacts(self) -> None:
        code, report, out = self.run_entries(F.synthetic_course(users="1"))
        self.assertEqual((code, report["status"]), (2, "refused"))
        self.assertNoPackageArtifacts(out)
        self.assertNoStageLeftovers()

    def test_success_leaves_exactly_package_build_and_reports(self) -> None:
        code, report, out = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        self.assertTrue(report["published"])
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["build", "conversion-report.json", "conversion-report.md", "package", "review.template.json"])
        self.assertEqual(len(list((out / "build").glob("*.zip"))), 1)
        self.assertEqual(len(list((out / "build").glob("*.sha256"))), 1)
        self.assertTrue(any(c["name"].startswith("published copy") and c["ok"] for c in report["integrity"]["checks"]))
        self.assertNoStageLeftovers()


# ====================================================================================== ZIP integrity tampering
class IntegrityTamperTests(Base):
    def setUp(self) -> None:
        super().setUp()
        code, self.report, self.out = self.run_entries(F.synthetic_course())
        assert code == 0
        pkg = self.out / "package"
        self.files = [{"path": p.relative_to(pkg).as_posix(), "sha256": pack.sha256_of(p)} for p in pkg.rglob("*") if p.is_file() and p.name != "manifest.json"]
        self.manifest_bytes = (pkg / "manifest.json").read_bytes()
        self.zip = next((self.out / "build").glob("*.zip"))

    def verify(self, target: Path) -> list[str]:
        checks = pack.verify(target, self.out / "package", self.files, self.manifest_bytes, 200 * 1024 * 1024)
        return [c["name"] for c in checks if not c["ok"]]

    def test_untouched_zip_verifies(self) -> None:
        self.assertEqual(self.verify(self.zip), [])

    def test_altered_entry_is_detected(self) -> None:
        tampered = self.tmp / "tampered.zip"
        with zipfile.ZipFile(self.zip) as zin, zipfile.ZipFile(tampered, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                zout.writestr(info, data + b"X" if info.filename.endswith(".pdf") else data)
        (self.tmp / "tampered.zip.sha256").write_text(self.zip.with_name(self.zip.name + ".sha256").read_text(), encoding="ascii")
        failed = self.verify(tampered)
        self.assertIn("sidecar SHA-256 equals the ZIP's SHA-256", failed)
        self.assertIn("every ZIP entry matches its recorded SHA-256", failed)

    def test_missing_extra_and_duplicate_entries_are_detected(self) -> None:
        extra = self.tmp / "extra.zip"
        with zipfile.ZipFile(self.zip) as zin, zipfile.ZipFile(extra, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                zout.writestr(info, zin.read(info.filename))
            zout.writestr("files/data/smuggled.csv", b"a,b")
        (self.tmp / "extra.zip.sha256").write_text(f"{pack.sha256_of(extra)}  extra.zip\n", encoding="ascii")
        self.assertIn("ZIP entries equal the package files", self.verify(extra))

    def test_wrong_or_missing_sidecar_is_detected(self) -> None:
        copy = self.tmp / "copy.zip"
        copy.write_bytes(self.zip.read_bytes())
        self.assertIn("sidecar SHA-256 equals the ZIP's SHA-256", self.verify(copy))  # no sidecar at all
        (self.tmp / "copy.zip.sha256").write_text("0" * 64 + "  copy.zip\n", encoding="ascii")
        self.assertIn("sidecar SHA-256 equals the ZIP's SHA-256", self.verify(copy))

    def test_package_file_changed_after_zipping_is_detected(self) -> None:
        (self.out / "package" / "manifest.json").write_bytes(self.manifest_bytes + b" ")
        self.assertIn("package directory matches the recorded checksums", self.verify(self.zip))

    def test_zip_size_limit_is_enforced(self) -> None:
        checks = pack.verify(self.zip, self.out / "package", self.files, self.manifest_bytes, 10)
        self.assertIn("zip size within the package limit", [c["name"] for c in checks if not c["ok"]])


# ====================================================================================== CLI
class CliExitCodeTests(Base):
    def main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def backup(self, entries: dict[str, bytes] | None = None) -> Path:
        self.n += 1
        path = self.tmp / f"cli{self.n}.mbz"
        path.write_bytes(F.mbz(entries or F.synthetic_course()))
        return path

    def test_exit_0_converted_and_incomplete_is_said_aloud(self) -> None:
        code, out, err = self.main(str(self.backup()), "--out", str(self.tmp / "ok"), "--key", "synthetic-systems-101", "--code", "SYN-101")
        self.assertEqual(code, 0)
        self.assertIn("converted", out)
        self.assertIn("INCOMPLETE", out)  # exit 0 must not read as "everything converted"
        self.assertEqual(err, "")

    def test_exit_0_complete_course_has_no_incomplete_warning(self) -> None:
        code, out, _ = self.main(str(self.backup(mini_course("<p>x</p>"))), "--out", str(self.tmp / "ok2"), "--key", "synthetic-systems-101", "--code", "SYN-101")
        self.assertEqual(code, 0)
        self.assertNotIn("INCOMPLETE", out)

    def test_exit_1_usage_errors_write_nothing(self) -> None:
        for flag, value in (("--key", "Bad Key"), ("--code", "a b"), ("--version", "v1"), ("--content-version", "0")):
            with self.subTest(flag=flag):
                out = self.tmp / f"u{flag.strip('-')}"
                options = {"--key": "synthetic-systems-101", "--code": "SYN-101", flag: value}
                args = [str(self.backup()), "--out", str(out)] + [token for pair in options.items() for token in pair]
                code, _, err = self.main(*args)
                self.assertEqual(code, 1, err)
                self.assertFalse(out.exists())
        code, _, err = self.main(str(self.tmp / "missing.mbz"), "--out", str(self.tmp / "u2"), "--key", "synthetic-systems-101")
        self.assertEqual(code, 1)
        busy = self.tmp / "busy"
        busy.mkdir()
        (busy / "x").write_text("x")
        self.assertEqual(self.main(str(self.backup()), "--out", str(busy), "--key", "synthetic-systems-101")[0], 1)
        self.assertEqual((busy / "x").read_text(), "x")

    def test_exit_2_refused(self) -> None:
        out = self.tmp / "ref"
        code, text, _ = self.main(str(self.backup(F.synthetic_course(users="1"))), "--out", str(out), "--key", "synthetic-systems-101", "--code", "SYN-101")
        self.assertEqual(code, 2)
        self.assertIn("refused", text)
        self.assertFalse((out / "package").exists())

    def test_exit_3_failed_validation(self) -> None:
        with mock.patch.object(cli, "check_package", return_value=["injected"]):
            code, text, _ = self.main(str(self.backup()), "--out", str(self.tmp / "inv"), "--key", "synthetic-systems-101", "--code", "SYN-101")
        self.assertEqual(code, 3)
        self.assertIn("failed_validation", text)

    def test_exit_4_internal_error_goes_to_stderr(self) -> None:
        with mock.patch.object(cli, "build_zip", side_effect=RuntimeError("x")):
            code, text, err = self.main(str(self.backup()), "--out", str(self.tmp / "boom"), "--key", "synthetic-systems-101", "--code", "SYN-101")
        self.assertEqual(code, 4)
        self.assertIn("nothing was published", err)
        self.assertEqual(text, "")

    def test_email_policy_option(self) -> None:
        backup = self.backup(mini_course(f"<p>Mail {PERSON}</p>"))
        code, _, _ = self.main(str(backup), "--out", str(self.tmp / "keep"), "--key", "synthetic-systems-101", "--code", "SYN-101", "--email-policy", "keep")
        self.assertEqual(code, 0)
        self.assertIn(PERSON, "\n".join(p.read_text(encoding="utf-8") for p in (self.tmp / "keep" / "package").rglob("*.md")))
        with self.assertRaises(SystemExit):  # argparse rejects an unknown policy
            with contextlib.redirect_stderr(io.StringIO()):
                cli.main([str(backup), "--out", str(self.tmp / "bad"), "--key", "synthetic-systems-101", "--email-policy", "shout"])


# ====================================================================================== network guard
class NetworkGuardDocumentationTests(unittest.TestCase):
    def test_limitation_is_documented_in_the_module(self) -> None:
        from moodle_converter import netguard

        self.assertIn("_socket", netguard.__doc__ or "")
        self.assertIn("--network none", netguard.__doc__ or "")
        self.assertIn("NOT a sandbox", netguard.__doc__ or "")

    def test_normal_socket_api_is_blocked_and_restored(self) -> None:
        import socket

        with no_network():
            for call in (lambda: socket.socket(), lambda: socket.getaddrinfo("example.org", 80), lambda: socket.create_connection(("example.org", 80), 1)):
                with self.assertRaises(ConversionRefused) as caught:
                    call()
                self.assertEqual(caught.exception.code, "NETWORK_FORBIDDEN")
        socket.socket().close()  # restored


if __name__ == "__main__":
    unittest.main()

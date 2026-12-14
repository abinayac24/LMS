"""Moodle features the universal package cannot carry must be REPORTED (never silently dropped) and must
make the conversion incomplete, so a reviewer has to decide. Also: stable identifiers, missing metadata and
duplicate identifiers. Synthetic backups only."""

import re
import unittest

from moodle_converter.tests import fixtures as F
from moodle_converter.tests.test_hardening import Base, mini_course


def _with_module_field(entries: dict[str, bytes], directory: str, old: str, new: str) -> dict[str, bytes]:
    name = f"{directory}/module.xml"
    assert old.encode() in entries[name], old
    entries = dict(entries)
    entries[name] = entries[name].replace(old.encode(), new.encode(), 1)
    return entries


def _xml(root: str, body: str = "") -> bytes:
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<{root}>{body}</{root}>'.encode()


class ActivityMetadataTests(Base):
    def test_completion_rule_is_reported_and_the_item_is_partial(self) -> None:
        entries = _with_module_field(mini_course("<p>Plain.</p>"), "activities/page_11",
                                     "<completion>0</completion>", "<completion>2</completion>")
        code, report, _ = self.run_entries(entries)
        self.assertEqual(code, 0)
        reasons = {(u["activityId"], u["reason"]) for u in report["unsupported"]}
        self.assertIn(("11", "COMPLETION_RULE_NOT_CARRIED"), reasons)
        status = {i["sourceId"]: i["status"] for i in report["items"]}
        self.assertEqual(status["page:11"], "partial")
        self.assertEqual(status["page:12"], "converted")
        self.assertFalse(report["completeness"]["complete"])

    def test_access_restriction_is_reported(self) -> None:
        restriction = '{"op":"&amp;","c":[{"type":"date","d":"&gt;=","t":1700000000}],"showc":[true]}'
        entries = _with_module_field(mini_course("<p>Plain.</p>"), "activities/page_11",
                                     "<availability>$@NULL@$</availability>", f"<availability>{restriction}</availability>")
        code, report, _ = self.run_entries(entries)
        self.assertEqual(code, 0)
        found = [u for u in report["unsupported"] if u["reason"] == "ACCESS_RESTRICTION_NOT_CARRIED"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["severity"], "warning")
        self.assertIn("unrestricted", found[0]["recommendedAction"])
        self.assertFalse(report["completeness"]["complete"])

    def test_section_restriction_is_reported_and_makes_the_course_incomplete(self) -> None:
        entries = dict(mini_course("<p>Plain.</p>"))
        name = "sections/section_1/section.xml"
        entries[name] = entries[name].replace(b"<availabilityjson>$@NULL@$</availabilityjson>",
                                              b'<availabilityjson>{"op":"&amp;","c":[],"showc":[]}</availabilityjson>')
        code, report, _ = self.run_entries(entries)
        self.assertEqual(code, 0)
        self.assertTrue(any(u["reason"] == "ACCESS_RESTRICTION_NOT_CARRIED" and u["activityType"] == "section"
                            for u in report["unsupported"]))
        self.assertIn("SECTION_RESTRICTION_NOT_CARRIED", {i["code"] for i in report["completeness"]["structureIssues"]})
        self.assertFalse(report["completeness"]["complete"])

    def test_plain_defaults_do_not_trigger_findings(self) -> None:
        code, report, _ = self.run_entries(mini_course("<p>Plain.</p>"))
        self.assertEqual(code, 0)
        self.assertTrue(report["completeness"]["complete"], report["completeness"])
        self.assertEqual(report["unsupported"], [])


class CourseFeatureTests(Base):
    def _course(self, **files: bytes) -> dict[str, bytes]:
        entries = dict(mini_course("<p>Plain.</p>"))
        entries.update(files)
        return entries

    def _issue_codes(self, entries: dict[str, bytes]) -> set[str]:
        code, report, _ = self.run_entries(entries)
        self.assertEqual(code, 0, report.get("validation"))
        return {i["code"] for i in report["completeness"]["structureIssues"]}

    def test_course_completion_criteria_are_reported(self) -> None:
        crit = _xml("course_completion", "<course_completion_criteria><id>1</id><criteriatype>4</criteriatype></course_completion_criteria>")
        self.assertIn("COURSE_COMPLETION_NOT_CARRIED", self._issue_codes(self._course(**{"course/completion.xml": crit})))

    def test_groups_badges_competencies_are_reported(self) -> None:
        codes = self._issue_codes(self._course(**{
            "groups.xml": _xml("groups", "<groupings></groupings><group id='1'><name>Team A</name></group>"),
            "badges.xml": _xml("badges", "<badge id='1'><name>Finisher</name></badge>"),
            "competencies.xml": _xml("competencies", "<competency><shortname>Reasoning</shortname></competency>"),
        }))
        self.assertTrue({"GROUPS_NOT_CARRIED", "BADGES_NOT_CARRIED", "COMPETENCIES_NOT_CARRIED"} <= codes, codes)

    def test_gradebook_flags_only_graded_activity_items(self) -> None:
        course_only = _xml("gradebook", "<grade_items><grade_item id='1'><itemtype>course</itemtype></grade_item></grade_items>")
        self.assertNotIn("GRADEBOOK_NOT_CARRIED", self._issue_codes(self._course(**{"gradebook.xml": course_only})))
        graded = _xml("gradebook", "<grade_items><grade_item id='2'><itemtype>mod</itemtype></grade_item></grade_items>")
        self.assertIn("GRADEBOOK_NOT_CARRIED", self._issue_codes(self._course(**{"gradebook.xml": graded})))

    def test_empty_skeleton_files_are_not_findings(self) -> None:
        codes = self._issue_codes(self._course(**{
            "course/completion.xml": _xml("course_completion"),
            "groups.xml": _xml("groups", "<groupings></groupings>"),
            "badges.xml": _xml("badges"),
        }))
        self.assertEqual(codes, set())

    def test_findings_never_copy_content(self) -> None:
        crit = _xml("course_completion", "<course_completion_criteria><note>CONFIDENTIAL-NOTE-991</note></course_completion_criteria>")
        _, _, out = self.run_entries(self._course(**{"course/completion.xml": crit}))
        self.assertNotIn(b"CONFIDENTIAL-NOTE-991", self.everything(out))


class VersionAndLayoutVariantTests(Base):
    """Documented layout variants: Moodle's own restore tasks read completion.xml, competencies.xml (course folder),
    groups.xml (backup root), gradebook.xml and badges.xml (backup root). Inner element names are not confirmed by
    official documentation, so unknown names must not hide a definition."""

    def _codes(self, **files: bytes) -> set[str]:
        entries = dict(mini_course("<p>Plain.</p>"))
        entries.update(files)
        code, report, _ = self.run_entries(entries)
        self.assertEqual(code, 0, report.get("validation"))
        return {i["code"] for i in report["completeness"]["structureIssues"]}

    def test_unknown_inner_element_names_are_still_detected(self) -> None:
        codes = self._codes(**{
            "course/completion.xml": _xml("course_completion", "<aggregation><method>1</method></aggregation>"),
            "course/competencies.xml": _xml("course_competencies", "<competencies><item><shortname>x</shortname></item></competencies>"),
            "groups.xml": _xml("groups", "<groupings><entry><name>a</name></entry></groupings>"),
            "badges.xml": _xml("badges", "<list><entry><name>b</name></entry></list>"),
        })
        self.assertTrue({"COURSE_COMPLETION_NOT_CARRIED", "COMPETENCIES_NOT_CARRIED", "GROUPS_NOT_CARRIED",
                         "BADGES_NOT_CARRIED"} <= codes, codes)

    def test_groups_file_at_the_backup_root_or_in_the_course_folder_is_found(self) -> None:
        group = _xml("groups", "<groups><group id='1'><name>A</name></group></groups>")
        self.assertIn("GROUPS_NOT_CARRIED", self._codes(**{"groups.xml": group}))
        self.assertIn("GROUPS_NOT_CARRIED", self._codes(**{"course/groups.xml": group}))

    def test_empty_containers_are_not_findings_whatever_they_are_called(self) -> None:
        self.assertEqual(self._codes(**{"groups.xml": _xml("groups", "<groupings/>"),
                                        "badges.xml": _xml("badges", "<badges/>"),
                                        "course/competencies.xml": _xml("course_competencies", "<competencies/>")}), set())

    def test_pre_2_7_date_restrictions_are_detected(self) -> None:
        entries = _with_module_field(mini_course("<p>Plain.</p>"), "activities/page_11",
                                     "<completion>0</completion>",
                                     "<completion>0</completion><availablefrom>1700000000</availablefrom><availableuntil>0</availableuntil>")
        code, report, _ = self.run_entries(entries)
        self.assertEqual(code, 0)
        self.assertTrue(any(u["reason"] == "ACCESS_RESTRICTION_NOT_CARRIED" for u in report["unsupported"]))

    def test_old_moodle_1_9_backup_format_is_refused(self) -> None:
        entries = dict(mini_course("<p>x</p>"))
        entries["moodle_backup.xml"] = entries["moodle_backup.xml"].replace(b"<format>moodle2</format>", b"<format>moodle1</format>")
        code, report, out = self.run_entries(entries)
        self.assertEqual(code, 2)
        self.assertFalse((out / "package").exists())

    def test_user_data_backup_is_refused_before_any_feature_detection(self) -> None:
        entries = dict(mini_course("<p>x</p>"))
        entries["moodle_backup.xml"] = entries["moodle_backup.xml"].replace(b"<name>users</name><value>0</value>", b"<name>users</name><value>1</value>")
        code, _, out = self.run_entries(entries)
        self.assertEqual(code, 2)
        self.assertFalse((out / "package").exists())

    def test_moodle_version_and_release_are_recorded_in_the_report(self) -> None:
        _, report, _ = self.run_entries(mini_course("<p>x</p>"))
        blob = str(report)
        self.assertIn("2022112800", blob)  # the backup's Moodle version number is carried into the report/source block


class IdentifiersAndMetadataTests(Base):
    def test_original_moodle_identifiers_are_preserved_in_the_package(self) -> None:
        code, report, out = self.run_entries(F.synthetic_course())
        self.assertEqual(code, 0)
        manifest = self.manifest(out)
        blob = str(manifest["extensions"]["agnohireIngestion"])
        for ref in ("page:21", "book:22", "resource:41", "assign:45"):
            self.assertIn(ref, blob, ref)
        for item in report["unsupported"]:
            self.assertTrue(item["activityId"])  # every unsupported item names its original Moodle id

    def test_source_ordering_is_preserved(self) -> None:
        _, _, out = self.run_entries(F.synthetic_course())
        manifest = self.manifest(out)
        foundations = manifest["course"]["modules"][1]["sections"]
        titles = [s["title"] for s in foundations]
        self.assertEqual(titles[0], "Foundations")
        self.assertLess(titles.index("Synthetic Book"), titles.index("Foundations (continued)"))

    def test_missing_course_xml_is_refused_without_artifacts(self) -> None:
        entries = dict(mini_course("<p>x</p>"))
        entries.pop("course/course.xml")
        code, report, out = self.run_entries(entries)
        self.assertEqual(code, 2)
        self.assertEqual(report["refusal"]["code"] if "refusal" in report else report.get("code"), "BACKUP_STRUCTURE_INVALID")
        self.assertFalse((out / "package").exists())

    def test_course_without_names_is_refused_or_defaulted_never_invented(self) -> None:
        entries = dict(mini_course("<p>x</p>"))
        entries["course/course.xml"] = re.sub(rb"<(fullname|shortname)>.*?</\1>", rb"<\1>$@NULL@$</\1>", entries["course/course.xml"])
        code, report, out = self.run_entries(entries)
        self.assertIn(code, (0, 2))
        if code == 0:  # the operator-supplied code/title carry the package; the report must say so
            self.assertTrue(any("COURSE" in w.get("code", "") or "TITLE" in w.get("code", "") for w in report["warnings"]) or
                            report["course"]["title"])

    def test_duplicate_module_ids_do_not_create_duplicate_lessons(self) -> None:
        entries = dict(mini_course("<p>x</p>"))
        entries["moodle_backup.xml"] = entries["moodle_backup.xml"].replace(
            b"</activities>",
            b"<activity><moduleid>11</moduleid><sectionid>1</sectionid><modulename>page</modulename>"
            b"<title>Lesson</title><directory>activities/page_11</directory></activity></activities>", 1)
        code, report, out = self.run_entries(entries)
        self.assertIn(code, (0, 2, 3))
        if code == 0:
            ids = [i["sourceId"] for i in report["items"]]
            self.assertEqual(len(ids), len(set(ids)))
            keys = [lesson["key"] for m in self.manifest(out)["course"]["modules"] for s in m["sections"] for lesson in s["lessons"]]
            self.assertEqual(len(keys), len(set(keys)))


if __name__ == "__main__":
    unittest.main()

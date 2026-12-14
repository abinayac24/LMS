"""Stage 3: read the Moodle 2+ backup structure (``moodle_backup.xml``, ``course/``, ``sections/``,
``activities/``, ``files.xml``) into a raw, Moodle-shaped model, and apply the privacy gate.

Only course *content* is read. Users, logs, grades, grade history, completion, badges, comments and
groups are never used for content: the gate below only *looks inside* those files to refuse the backup
when they hold user-specific records (the files are named in the refusal; their contents never leave this
function). Question banks are only *counted*; their questions, answers and feedback are never read into
memory. Activity data of assessment and collaborative modules is not read either: the converter needs
only their module record and name.
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from .archive import Extracted
from .errors import ConversionRefused
from .limits import Limits
from .xmlsafe import attr_int, integer, parse_xml, text

# Modules whose own XML is read for content. Everything else: only module.xml + the name.
CONTENT_MODULES = frozenset({"page", "label", "book", "resource", "folder", "url", "assign"})
_NAME_ONLY_MODULES = frozenset({"quiz", "forum", "scorm", "h5pactivity", "lti", "chat", "choice", "feedback",
                                "survey", "wiki", "data", "workshop", "glossary", "lesson", "imscp",
                                "bigbluebuttonbn", "qbank", "subsection"})  # fmt: skip


@dataclass
class BackupInfo:
    name: str | None
    moodle_version: str | None
    moodle_release: str | None
    backup_release: str | None
    backup_date: int | None
    original_course_id: int | None
    original_fullname: str | None
    original_shortname: str | None
    backup_type: str | None
    backup_format: str | None
    root_settings: dict[str, str] = field(default_factory=dict)
    activity_settings: dict[str, dict[str, str]] = field(default_factory=dict)  # "page_5" -> {name: value}
    section_settings: dict[str, dict[str, str]] = field(default_factory=dict)  # "section_3" -> ...
    content_activities: list["ContentActivity"] = field(default_factory=list)
    content_sections: list["ContentSection"] = field(default_factory=list)
    include_files: str | None = None


@dataclass
class ContentActivity:
    moduleid: int
    sectionid: int | None
    modulename: str
    title: str | None
    directory: str


@dataclass
class ContentSection:
    sectionid: int
    title: str | None
    directory: str


@dataclass
class Course:
    id: int | None
    contextid: int | None
    shortname: str | None
    fullname: str | None
    summary: str | None
    summaryformat: int
    format: str | None
    lang: str | None


@dataclass
class Section:
    id: int
    number: int
    name: str | None
    summary: str | None
    summaryformat: int
    sequence: list[int]
    visible: bool
    component: str | None  # delegated sections (Moodle 4.5 subsections)
    directory: str
    restricted: bool = False  # an access restriction (availability) is set on the section


@dataclass
class Activity:
    moduleid: int
    modulename: str
    sectionid: int | None
    visible: bool
    stealth: bool  # visible but not shown on the course page
    contextid: int | None
    directory: str
    title: str | None  # from moodle_backup.xml contents (always available)
    included: bool
    data: ET.Element | None  # the module's own element (<page>, <book>, ...) for content modules
    missing: bool = False  # listed but its directory/data is absent
    completion: int = 0  # Moodle completion tracking mode (0 none, 1 manual, 2 automatic); never carried over
    restricted: bool = False  # an access restriction (availability) is set; never carried over


@dataclass
class FileRec:
    id: int | None
    contenthash: str
    contextid: int | None
    component: str
    filearea: str
    itemid: int
    filepath: str
    filename: str
    mimetype: str | None
    filesize: int | None
    licence: str | None
    has_author: bool
    sortorder: int


class FileIndex:
    def __init__(self, records: list[FileRec]) -> None:
        self.records = records
        self.by_key: dict[tuple[int | None, str, str, int, str, str], FileRec] = {}
        self.by_area: dict[tuple[int | None, str, str, int], list[FileRec]] = {}
        for rec in records:
            self.by_key.setdefault((rec.contextid, rec.component, rec.filearea, rec.itemid, rec.filepath, rec.filename), rec)
            self.by_area.setdefault((rec.contextid, rec.component, rec.filearea, rec.itemid), []).append(rec)
        for files in self.by_area.values():
            files.sort(key=lambda r: (r.filepath, r.filename, r.id or 0))

    def lookup(self, contextid: int | None, component: str, filearea: str, itemid: int, path: str) -> FileRec | None:
        """``path`` is "/dir/name" as decoded from @@PLUGINFILE@@."""
        directory, _, name = path.rpartition("/")
        return self.by_key.get((contextid, component, filearea, itemid, (directory or "") + "/", name))

    def area(self, contextid: int | None, component: str, filearea: str, itemid: int) -> list[FileRec]:
        return list(self.by_area.get((contextid, component, filearea, itemid), []))


@dataclass
class MoodleBackup:
    info: BackupInfo
    course: Course
    sections: list[Section]  # ordered by number
    activities: dict[int, Activity]
    files: FileIndex
    question_count: int | None  # None when there is no question bank file
    extracted: Extracted
    structure_issues: list[dict[str, str]] = field(default_factory=list)  # backup-level problems (code, severity, detail)


def _xml(extracted: Extracted, name: str, limits: Limits, required: bool = True) -> ET.Element | None:
    if name not in extracted.files:
        if required:
            raise ConversionRefused("BACKUP_STRUCTURE_INVALID", f"The backup has no {name}.", name)
        return None
    return parse_xml(extracted.read_bytes(name), name, limits)


def _is_set(value: str | None) -> bool:
    return value is not None and value.strip() not in ("", "0", "null", "{}")


def _legacy_restricted(el: ET.Element | None) -> bool:
    """Moodle 2.0 to 2.6 backups stored date restrictions as separate fields (``availablefrom``/``availableuntil``)."""
    return any(_is_set(text(el, tag)) for tag in ("availablefrom", "availableuntil"))


def _fmt(value: int | None) -> int:
    return value if value in (0, 1, 2, 4) else 1


def read_backup(extracted: Extracted, limits: Limits) -> MoodleBackup:
    root = _xml(extracted, "moodle_backup.xml", limits)
    assert root is not None
    info_el = root.find("information")
    if info_el is None:
        raise ConversionRefused("BACKUP_STRUCTURE_INVALID", "moodle_backup.xml has no <information>.")
    detail = info_el.find("details/detail")
    info = BackupInfo(
        name=text(info_el, "name"),
        moodle_version=text(info_el, "moodle_version"),
        moodle_release=text(info_el, "moodle_release"),
        backup_release=text(info_el, "backup_release"),
        backup_date=integer(info_el, "backup_date"),
        original_course_id=integer(info_el, "original_course_id"),
        original_fullname=text(info_el, "original_course_fullname"),
        original_shortname=text(info_el, "original_course_shortname"),
        backup_type=text(detail, "type"),
        backup_format=text(detail, "format"),
        include_files=text(info_el, "include_files"),
    )
    for setting in info_el.findall("settings/setting"):
        level, name, value = text(setting, "level"), text(setting, "name"), text(setting, "value") or ""
        if not name:
            continue
        if level == "root":
            info.root_settings[name] = value
        elif level == "activity":
            info.activity_settings.setdefault(text(setting, "activity") or "", {})[name] = value
        elif level == "section":
            info.section_settings.setdefault(text(setting, "section") or "", {})[name] = value
    for el in info_el.findall("contents/activities/activity"):
        moduleid = integer(el, "moduleid")
        modulename = (text(el, "modulename") or "").strip()
        directory = (text(el, "directory") or "").strip()
        if moduleid is None or not modulename or not directory:
            raise ConversionRefused("BACKUP_STRUCTURE_INVALID", "An activity entry in moodle_backup.xml is incomplete.")
        info.content_activities.append(
            ContentActivity(moduleid, integer(el, "sectionid"), modulename, text(el, "title"), directory)
        )
    for el in info_el.findall("contents/sections/section"):
        sectionid = integer(el, "sectionid")
        directory = (text(el, "directory") or "").strip()
        if sectionid is None or not directory:
            raise ConversionRefused("BACKUP_STRUCTURE_INVALID", "A section entry in moodle_backup.xml is incomplete.")
        info.content_sections.append(ContentSection(sectionid, text(el, "title"), directory))

    _gate(info, extracted, limits)

    course_el = _xml(extracted, "course/course.xml", limits)
    assert course_el is not None
    course = Course(
        id=attr_int(course_el, "id"),
        contextid=attr_int(course_el, "contextid"),
        shortname=text(course_el, "shortname"),
        fullname=text(course_el, "fullname"),
        summary=text(course_el, "summary"),
        summaryformat=_fmt(integer(course_el, "summaryformat")),
        format=text(course_el, "format"),
        lang=text(course_el, "lang"),
    )

    sections: list[Section] = []
    for entry in info.content_sections:
        el = _xml(extracted, f"{entry.directory}/section.xml", limits)
        assert el is not None
        sequence_raw = text(el, "sequence") or ""
        sequence = [int(x) for x in sequence_raw.split(",") if x.strip().isdigit()]
        component = text(el, "component")
        sections.append(
            Section(
                id=attr_int(el, "id") or entry.sectionid,
                number=integer(el, "number") if integer(el, "number") is not None else 10_000 + len(sections),
                name=text(el, "name"),
                summary=text(el, "summary"),
                summaryformat=_fmt(integer(el, "summaryformat")),
                sequence=sequence,
                visible=(integer(el, "visible") if integer(el, "visible") is not None else 1) == 1,
                component=component.strip() if component and component.strip() else None,
                directory=entry.directory,
                restricted=_is_set(text(el, "availabilityjson")) or _legacy_restricted(el),
            )
        )
    sections.sort(key=lambda s: (s.number, s.id))

    activities: dict[int, Activity] = {}
    for entry in info.content_activities:
        key = entry.directory.rsplit("/", 1)[-1]  # "page_5"
        settings = info.activity_settings.get(key, {})
        included = settings.get(f"{key}_included", "1") != "0"
        module_name = f"{entry.directory}/module.xml"
        data_name = f"{entry.directory}/{entry.modulename}.xml"
        if not included or module_name not in extracted.files:
            activities[entry.moduleid] = Activity(
                entry.moduleid, entry.modulename, entry.sectionid, True, False, None, entry.directory,
                entry.title, included, None, missing=included,
            )
            continue
        module_el = _xml(extracted, module_name, limits)
        visible = integer(module_el, "visible")
        on_page = integer(module_el, "visibleoncoursepage")
        contextid = None
        data_el = None
        missing = False
        if entry.modulename in CONTENT_MODULES:
            activity_root = _xml(extracted, data_name, limits, required=False)
            if activity_root is None:
                missing = True
            else:
                contextid = attr_int(activity_root, "contextid")
                data_el = activity_root.find(entry.modulename)
                missing = data_el is None
        activities[entry.moduleid] = Activity(
            moduleid=entry.moduleid,
            modulename=entry.modulename,
            sectionid=integer(module_el, "sectionid") or entry.sectionid,
            visible=(visible if visible is not None else 1) == 1,
            stealth=(visible if visible is not None else 1) == 1 and on_page == 0,
            contextid=contextid,
            directory=entry.directory,
            title=entry.title,
            included=True,
            data=data_el,
            missing=missing,
            completion=integer(module_el, "completion") or 0,
            restricted=_is_set(text(module_el, "availability")) or _legacy_restricted(module_el),
        )

    files_root = _xml(extracted, "files.xml", limits, required=False)
    records: list[FileRec] = []
    structure_issues: list[dict[str, str]] = []
    if files_root is None:
        if (info.include_files or "").strip() == "0":
            structure_issues.append({"code": "FILES_NOT_INCLUDED", "severity": "warning",
                                     "detail": "the backup was made without files: every file and embedded image is missing"})
        else:
            structure_issues.append({"code": "FILES_INDEX_MISSING", "severity": "error",
                                     "detail": "files.xml is absent although the backup should contain it: every file and "
                                               "embedded image is treated as missing; re-export the backup"})
    if files_root is not None:
        for el in files_root.findall("file"):
            contenthash = (text(el, "contenthash") or "").strip().lower()
            filename = text(el, "filename") or ""
            if not contenthash or filename in ("", "."):
                continue  # directory rows
            records.append(
                FileRec(
                    id=attr_int(el, "id"),
                    contenthash=contenthash,
                    contextid=integer(el, "contextid"),
                    component=(text(el, "component") or "").strip(),
                    filearea=(text(el, "filearea") or "").strip(),
                    itemid=integer(el, "itemid") or 0,
                    filepath=text(el, "filepath") or "/",
                    filename=filename,
                    mimetype=text(el, "mimetype"),
                    filesize=integer(el, "filesize"),
                    licence=(text(el, "license") or "").strip() or None,
                    has_author=bool((text(el, "author") or "").strip()),
                    sortorder=integer(el, "sortorder") or 0,
                )
            )
    structure_issues.extend(_unconverted_course_features(extracted, limits))
    if any(r.component == "user" for r in records):
        raise ConversionRefused("USER_DATA_PRESENT", "The backup contains user files; re-export without user data.")

    question_count = None
    questions_root = _xml(extracted, "questions.xml", limits, required=False)
    if questions_root is not None:
        question_count = sum(1 for _ in questions_root.iter("question"))
        del questions_root  # never kept: questions, answers and feedback are not converted

    return MoodleBackup(info, course, sections, activities, FileIndex(records), question_count, extracted,
                        structure_issues)


def _gate(info: BackupInfo, extracted: Extracted, limits: Limits) -> None:
    """Refuse anything but a course backup without user data."""
    if (info.backup_format or "").strip() != "moodle2":
        raise ConversionRefused("BACKUP_FORMAT_UNSUPPORTED", "Only Moodle 2+ (moodle2) backups are supported.")
    if (info.backup_type or "").strip() != "course":
        raise ConversionRefused("BACKUP_TYPE_UNSUPPORTED", "Only whole-course backups are supported.")
    if info.root_settings.get("users", "0") != "0":
        raise ConversionRefused("USER_DATA_PRESENT", "The backup includes users; re-export with 'Include enrolled users' off.")
    if info.root_settings.get("anonymize", "0") != "0":
        raise ConversionRefused(
            "USER_DATA_PRESENT", "Anonymised user data is not accepted (user-authored content would remain)."
        )
    for key, settings in info.activity_settings.items():
        if settings.get(f"{key}_userinfo", "0") != "0":
            raise ConversionRefused("USER_DATA_PRESENT", "An activity includes user information.", key)
    for key, settings in info.section_settings.items():
        if settings.get(f"{key}_userinfo", "0") != "0":
            raise ConversionRefused("USER_DATA_PRESENT", "A section includes user information.", key)
    users = _xml(extracted, "users.xml", limits, required=False)
    if users is not None and users.find("user") is not None:
        raise ConversionRefused("USER_DATA_PRESENT", "users.xml contains user records.")
    enrolments = _xml(extracted, "course/enrolments.xml", limits, required=False)
    if enrolments is not None and any(True for _ in enrolments.iter("enrolment")):
        raise ConversionRefused("USER_DATA_PRESENT", "The backup contains user enrolments.")
    roles = _xml(extracted, "course/roles.xml", limits, required=False)
    if roles is not None and any(True for _ in roles.iter("assignment")):
        raise ConversionRefused("USER_DATA_PRESENT", "The backup contains role assignments.")
    _refuse_user_data_files(extracted, limits)


# Files that Moodle fills with per-user records when users are included. With users excluded they are
# absent or empty skeletons, so a record inside one means the backup's own settings do not tell the truth.
_USER_RECORD_FILES = frozenset({
    "gradebook.xml", "grades.xml", "grade_history.xml", "logs.xml", "comments.xml", "completion.xml",
    "badges.xml", "groups.xml", "xapistate.xml",
})
_USER_ELEMENTS = frozenset({"userid", "user", "username"})
MAX_USER_DATA_FILES_NAMED = 10


def _refuse_user_data_files(extracted: Extracted, limits: Limits) -> None:
    """Refuse a backup whose per-user files hold records, even when its settings say ``users=0``.

    Previously such files were ignored: nothing leaked, but a mislabelled backup with user data was accepted.
    The offending *file names* are reported (never their contents)."""
    offenders: list[str] = []
    for name in sorted(extracted.files):
        base = name.rsplit("/", 1)[-1]
        if base not in _USER_RECORD_FILES and base != "inforef.xml":
            continue
        root = parse_xml(extracted.read_bytes(name), name, limits)
        if base == "inforef.xml":
            holds_users = root.find("userref/user") is not None
        else:
            holds_users = any(el.tag in _USER_ELEMENTS for el in root.iter())
        if holds_users:
            offenders.append(name)
    if offenders:
        shown = ", ".join(offenders[:MAX_USER_DATA_FILES_NAMED]) + (" ..." if len(offenders) > MAX_USER_DATA_FILES_NAMED else "")
        raise ConversionRefused(
            "USER_DATA_PRESENT",
            f"{len(offenders)} file(s) contain user-specific records although the backup declares no user data; "
            "re-export without user data",
            shown,
        )


# Course-level Moodle features that the universal package cannot represent. A backup that uses one of them is
# reported (never silently reduced): the structure issue makes the conversion INCOMPLETE and every finding needs a
# reviewer decision. Only the *presence* of definitions is detected; no content is read or kept. Layout caveat: the
# element names below follow the Moodle backup layout as understood and are verified with synthetic backups only.
_FEATURE_FILES = {
    "completion.xml": ("COURSE_COMPLETION_NOT_CARRIED", "course completion criteria are defined; they are not carried over"),
    "groups.xml": ("GROUPS_NOT_CARRIED", "groups or groupings are defined; they are not carried over"),
    "gradebook.xml": ("GRADEBOOK_NOT_CARRIED", "graded items beyond the course total are defined; grading is not carried over"),
    "badges.xml": ("BADGES_NOT_CARRIED", "badges are defined; they are not carried over"),
    "competencies.xml": ("COMPETENCIES_NOT_CARRIED", "competencies are defined; they are not carried over"),
}


def _has_nested_records(root: ET.Element) -> bool:
    """True when the document holds at least one record: an element with child elements at least one level below the
    root (an empty skeleton such as ``<groups><groupings/></groups>`` has none; ``<groups><group><name/></group></groups>`` has one). Used where the inner element names
    are not confirmed by official Moodle evidence, so that an unknown name cannot hide a definition."""
    def walk(el: ET.Element, depth: int) -> bool:
        if depth >= 1 and len(el) > 0:
            return True
        return any(walk(child, depth + 1) for child in el)

    return walk(root, 0)


def _defines_feature(base: str, root: ET.Element) -> bool:
    """File NAMES are confirmed by Moodle's own restore tasks (restore_course_task / restore_final_task). The inner
    element names are NOT confirmed by official documentation, so a file is also treated as defining the feature when
    it holds nested records under any element name. The gradebook always holds the course total, so only graded
    activity or manual items count (``itemtype`` mirrors the documented grade_items column)."""
    if base == "gradebook.xml":
        return any((el.tag == "itemtype" and (el.text or "").strip() in ("mod", "manual")) for el in root.iter())
    return _has_nested_records(root)


def _unconverted_course_features(extracted: Extracted, limits: Limits) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for name in sorted(extracted.files):
        base = name.rsplit("/", 1)[-1]
        if base not in _FEATURE_FILES:
            continue
        root = parse_xml(extracted.read_bytes(name), name, limits)
        if _defines_feature(base, root):
            code, detail = _FEATURE_FILES[base]
            issues.append({"code": code, "severity": "warning", "detail": detail})
    return issues

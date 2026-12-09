"""Synthetic Moodle backups, built in memory from invented content (no real backup is ever used).

``synthetic_course()`` returns the files of a small Moodle 4.1-style course backup that exercises every
mapping and every unsupported case. Marker strings let the tests prove that assessment answers,
feedback, author names and e-mail addresses never reach the output.
"""

import gzip
import hashlib
import io
import struct
import tarfile
import zipfile
import zlib
from xml.sax.saxutils import escape

SECRET_ANSWER = "SECRET-ANSWER-7731"
SECRET_FEEDBACK = "SECRET-FEEDBACK-4410"
AUTHOR_NAME = "Ada Synthetic-Author"
USER_EMAIL = "learner.synthetic@example.invalid"
VIDEO_ID = "abcdefghijk"  # 11 characters, YouTube-shaped, invented


def png_1x1() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    pixels = zlib.compress(b"\x00\xff\x00\x00", 9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"
MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 32
ZIP_BYTES = b"PK\x03\x04" + b"\x00" * 60


def x(value: str | None) -> str:
    return "$@NULL@$" if value is None else escape(value)


class CourseBuilder:
    def __init__(self) -> None:
        self.entries: dict[str, bytes] = {}
        self.sections: list[dict[str, object]] = []
        self.activities: list[dict[str, object]] = []
        self.file_rows: list[str] = []
        self.root_settings = {"users": "0", "anonymize": "0", "activities": "1", "blocks": "0", "files": "1"}
        self._file_id = 1000

    # ---- files
    def file(self, contextid: int, component: str, filearea: str, itemid: int, filename: str, data: bytes,
             *, filepath: str = "/", sortorder: int = 0, include_bytes: bool = True, mimetype: str = "application/octet-stream") -> str:
        h = hashlib.sha1(data).hexdigest()  # noqa: S324 - Moodle's content hash
        if include_bytes:
            self.entries[f"files/{h[:2]}/{h}"] = data
        self._file_id += 1
        self.file_rows.append(
            f'<file id="{self._file_id}"><contenthash>{h}</contenthash><contextid>{contextid}</contextid>'
            f"<component>{component}</component><filearea>{filearea}</filearea><itemid>{itemid}</itemid>"
            f"<filepath>{x(filepath)}</filepath><filename>{x(filename)}</filename><userid>2</userid>"
            f"<filesize>{len(data)}</filesize><mimetype>{mimetype}</mimetype><status>0</status>"
            f"<timecreated>1700000000</timecreated><timemodified>1700000000</timemodified><source>{x(filename)}</source>"
            f"<author>{x(AUTHOR_NAME)}</author><license>cc-4.0</license><sortorder>{sortorder}</sortorder>"
            f"<repositorytype>$@NULL@$</repositorytype><repositoryid>$@NULL@$</repositoryid><reference>$@NULL@$</reference></file>"
        )
        return h

    # ---- structure
    def section(self, sid: int, number: int, name: str | None, sequence: list[int], summary: str = "", visible: int = 1) -> None:
        self.sections.append({"id": sid, "number": number, "name": name})
        self.entries[f"sections/section_{sid}/section.xml"] = (
            f'<?xml version="1.0" encoding="UTF-8"?>\n<section id="{sid}"><number>{number}</number><name>{x(name)}</name>'
            f"<summary>{x(summary)}</summary><summaryformat>1</summaryformat><sequence>{','.join(map(str, sequence))}</sequence>"
            f"<visible>{visible}</visible><availabilityjson>$@NULL@$</availabilityjson><component>$@NULL@$</component>"
            f"<itemid>$@NULL@$</itemid><timemodified>1700000000</timemodified></section>"
        ).encode("utf-8")

    def activity(self, moduleid: int, sectionid: int, modulename: str, title: str, inner: str | None,
                 *, visible: int = 1, on_page: int = 1) -> int:
        contextid = 100 + moduleid
        directory = f"activities/{modulename}_{moduleid}"
        self.activities.append({"moduleid": moduleid, "sectionid": sectionid, "modulename": modulename, "title": title, "directory": directory})
        self.entries[f"{directory}/module.xml"] = (
            f'<?xml version="1.0" encoding="UTF-8"?>\n<module id="{moduleid}" version="2022112800"><modulename>{modulename}</modulename>'
            f"<sectionid>{sectionid}</sectionid><sectionnumber>0</sectionnumber><idnumber></idnumber><added>1700000000</added>"
            f"<score>0</score><indent>0</indent><visible>{visible}</visible><visibleoncoursepage>{on_page}</visibleoncoursepage>"
            f"<visibleold>1</visibleold><groupmode>0</groupmode><groupingid>0</groupingid><completion>0</completion>"
            f"<availability>$@NULL@$</availability><showdescription>0</showdescription></module>"
        ).encode("utf-8")
        if inner is not None:
            self.entries[f"{directory}/{modulename}.xml"] = (
                f'<?xml version="1.0" encoding="UTF-8"?>\n<activity id="{moduleid}" moduleid="{moduleid}" modulename="{modulename}" '
                f'contextid="{contextid}">{inner}</activity>'
            ).encode("utf-8")
        self.entries[f"{directory}/inforef.xml"] = b'<?xml version="1.0" encoding="UTF-8"?>\n<inforef></inforef>'
        return contextid

    def build(self, *, fullname: str = "Synthetic Systems 101", shortname: str = "SYN 101") -> dict[str, bytes]:
        activities_xml = "".join(
            f"<activity><moduleid>{a['moduleid']}</moduleid><sectionid>{a['sectionid']}</sectionid>"
            f"<modulename>{a['modulename']}</modulename><title>{x(str(a['title']))}</title><directory>{a['directory']}</directory></activity>"
            for a in self.activities
        )
        sections_xml = "".join(
            f"<section><sectionid>{s['id']}</sectionid><title>{x(str(s['name'] or s['number']))}</title><directory>sections/section_{s['id']}</directory></section>"
            for s in self.sections
        )
        settings = "".join(
            f"<setting><level>root</level><name>{k}</name><value>{v}</value></setting>" for k, v in self.root_settings.items()
        )
        for a in self.activities:
            key = f"{a['modulename']}_{a['moduleid']}"
            settings += (f"<setting><level>activity</level><activity>{key}</activity><name>{key}_included</name><value>1</value></setting>"
                         f"<setting><level>activity</level><activity>{key}</activity><name>{key}_userinfo</name><value>0</value></setting>")
        self.entries["moodle_backup.xml"] = (
            '<?xml version="1.0" encoding="UTF-8"?>\n<moodle_backup><information>'
            "<name>backup-moodle2-course-5-syn101-20231114-0000-nu.mbz</name><moodle_version>2022112800</moodle_version>"
            "<moodle_release>4.1 (Build: 20221128)</moodle_release><backup_version>2022112800</backup_version>"
            "<backup_release>4.1</backup_release><backup_date>1700000000</backup_date><mnet_remoteusers>0</mnet_remoteusers>"
            f"<include_files>1</include_files><original_course_id>5</original_course_id><original_course_format>topics</original_course_format>"
            f"<original_course_fullname>{x(fullname)}</original_course_fullname><original_course_shortname>{x(shortname)}</original_course_shortname>"
            '<details><detail backup_id="0123456789abcdef"><type>course</type><format>moodle2</format><interactive>1</interactive>'
            "<mode>10</mode><execution>1</execution><executiontime>0</executiontime></detail></details>"
            f"<contents><activities>{activities_xml}</activities><sections>{sections_xml}</sections>"
            "<course><courseid>5</courseid><title>SYN 101</title><directory>course</directory></course></contents>"
            f"<settings>{settings}</settings></information></moodle_backup>"
        ).encode("utf-8")
        self.entries["course/course.xml"] = (
            '<?xml version="1.0" encoding="UTF-8"?>\n<course id="5" contextid="10">'
            f"<shortname>{x(shortname)}</shortname><fullname>{x(fullname)}</fullname><idnumber></idnumber>"
            f"<summary>{x('<p>An invented course used only for converter tests.</p>')}</summary><summaryformat>1</summaryformat>"
            "<format>topics</format><showgrades>1</showgrades><lang></lang><visible>1</visible></course>"
        ).encode("utf-8")
        self.entries["course/enrolments.xml"] = b'<?xml version="1.0" encoding="UTF-8"?>\n<enrolments><enrols></enrols></enrolments>'
        self.entries["course/roles.xml"] = b'<?xml version="1.0" encoding="UTF-8"?>\n<roles><role_overrides></role_overrides><role_assignments></role_assignments></roles>'
        self.entries["files.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<files>' + "".join(self.file_rows) + "</files>").encode("utf-8")
        self.entries["users.xml"] = b'<?xml version="1.0" encoding="UTF-8"?>\n<users></users>'
        self.entries[".ARCHIVE_INDEX"] = b"Moodle archive file index. Count: 0\n"
        return dict(self.entries)


def _page(name: str, content: str, intro: str = "") -> str:
    return (f'<page id="1"><name>{x(name)}</name><intro>{x(intro)}</intro><introformat>1</introformat>'
            f"<content>{x(content)}</content><contentformat>1</contentformat><legacyfiles>0</legacyfiles>"
            "<display>5</display><revision>1</revision></page>")


def _simple(module: str, name: str, intro: str = "", extra: str = "") -> str:
    return f'<{module} id="1"><name>{x(name)}</name><intro>{x(intro)}</intro><introformat>1</introformat>{extra}</{module}>'


PAGE_HTML = (
    "<h2>Why systems matter</h2>"
    f'<p>Systems thinking helps you <strong>see connections</strong>. Ask <a href="mailto:{USER_EMAIL}">the tutor</a>.</p>'
    '<p><img src="@@PLUGINFILE@@/diagram.png" alt="System diagram"></p>'
    f'<iframe src="https://www.youtube.com/embed/{VIDEO_ID}" title="Intro video"></iframe>'
    "<table><tr><th>Part</th><th>Role</th></tr><tr><td>Input</td><td>Data in</td></tr></table>"
    '<pre class="language-python">print("hello")</pre>'
    '<p>Read the <a href="https://docs.example.org/guide?utm_source=moodle">guide</a>.</p>'
    '<script>alert("x")</script>'
)


def synthetic_course(*, users: str = "0", inject_doctype: bool = False) -> dict[str, bytes]:
    b = CourseBuilder()
    b.root_settings["users"] = users
    # section 0 (no name -> Moodle default "General")
    b.section(1, 0, None, [11], summary="<p>Welcome to the <strong>synthetic</strong> course.</p>")
    b.activity(11, 1, "label", "Read the course guide first.", _simple("label", "Read the course guide first.", "<p>Read the course guide first.</p>"))
    # section 1
    b.section(2, 1, "Foundations", [21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32])
    ctx = b.activity(21, 2, "page", "Systems overview", _page("Systems overview", PAGE_HTML, "<p>What this page covers.</p>"))
    b.file(ctx, "mod_page", "content", 0, "diagram.png", png_1x1(), mimetype="image/png")
    chapters = (
        '<chapters><chapter id="1"><pagenum>1</pagenum><subchapter>0</subchapter><title>Chapter one</title>'
        f"<content>{x('<p>Chapter one text.</p>')}</content><contentformat>1</contentformat><hidden>0</hidden></chapter>"
        '<chapter id="2"><pagenum>2</pagenum><subchapter>0</subchapter><title>Hidden chapter</title>'
        f"<content>{x('<p>Not for students.</p>')}</content><contentformat>1</contentformat><hidden>1</hidden></chapter>"
        '<chapter id="3"><pagenum>3</pagenum><subchapter>1</subchapter><title>Sub one</title>'
        f"<content>{x('<p>Sub text.</p>')}</content><contentformat>1</contentformat><hidden>0</hidden></chapter></chapters>"
    )
    b.activity(22, 2, "book", "Synthetic Book", _simple("book", "Synthetic Book", "<p>A short book.</p>", chapters))
    b.activity(23, 2, "url", "Intro video", _simple("url", "Intro video", "", f"<externalurl>https://youtu.be/{VIDEO_ID}</externalurl>"))
    b.activity(24, 2, "url", "Reference guide", _simple("url", "Reference guide", "<p>The official guide.</p>",
                                                        "<externalurl>https://docs.example.org/guide?utm_source=moodle&amp;page=2</externalurl>"))
    b.activity(25, 2, "url", "Old site", _simple("url", "Old site", "", "<externalurl>http://insecure.example.org/</externalurl>"))
    b.activity(26, 2, "page", "Draft page", _page("Draft page", "<p>Hidden draft.</p>"), visible=0)
    b.activity(27, 2, "quiz", "Check your understanding", f'<quiz id="1"><name>Check your understanding</name><intro>{x("<p>" + SECRET_FEEDBACK + "</p>")}</intro></quiz>')
    b.activity(28, 2, "forum", "Discussion", _simple("forum", "Discussion"))
    b.activity(29, 2, "scorm", "Interactive module", _simple("scorm", "Interactive module"))
    b.activity(30, 2, "h5pactivity", "Drag and drop", _simple("h5pactivity", "Drag and drop"))
    b.activity(31, 2, "lti", "External lab", _simple("lti", "External lab"))
    b.activity(32, 2, "customthing", "Mystery plugin", _simple("customthing", "Mystery plugin"))
    # section 2
    b.section(3, 2, "Materials", [41, 42, 43, 44, 45, 46])
    ctx = b.activity(41, 3, "resource", "Course handbook", _simple("resource", "Course handbook", "<p>Read before week 1.</p>"))
    b.file(ctx, "mod_resource", "content", 0, "handbook.pdf", PDF, sortorder=1, mimetype="application/pdf")
    ctx = b.activity(42, 3, "resource", "Starter bundle", _simple("resource", "Starter bundle"))
    b.file(ctx, "mod_resource", "content", 0, "bundle.zip", ZIP_BYTES, sortorder=1)
    ctx = b.activity(43, 3, "resource", "Lost slides", _simple("resource", "Lost slides"))
    b.file(ctx, "mod_resource", "content", 0, "missing.pdf", PDF + b"% lost", sortorder=1, include_bytes=False)
    ctx = b.activity(44, 3, "folder", "Lab files", _simple("folder", "Lab files", "<p>Files for the lab.</p>"))
    b.file(ctx, "mod_folder", "content", 0, "notes.txt", b"Lab notes\n")
    b.file(ctx, "mod_folder", "content", 0, "figure.png", png_1x1() + b"")
    b.file(ctx, "mod_folder", "content", 0, "script.sh", b"#!/bin/sh\necho hi\n")
    b.file(ctx, "mod_folder", "content", 0, "data.csv", b"a,b\n1,2\n", filepath="/raw/")
    ctx = b.activity(45, 3, "assign", "Design task", _simple("assign", "Design task", "<p>Describe a system you use daily.</p>",
                                                             "<grade>100</grade><duedate>1700600000</duedate>"))
    b.file(ctx, "mod_assign", "introattachment", 0, "brief.pdf", PDF + b"% brief", mimetype="application/pdf")
    ctx = b.activity(46, 3, "resource", "Lecture recording", _simple("resource", "Lecture recording"))
    b.file(ctx, "mod_resource", "content", 0, "lecture.mp4", MP4, sortorder=1, mimetype="video/mp4")
    # section 3: hidden
    b.section(4, 3, "Hidden extras", [51], visible=0)
    b.activity(51, 4, "page", "Secret page", _page("Secret page", "<p>Hidden section content.</p>"))
    entries = b.build()
    entries["questions.xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<question_categories><question_category id="1"><name>Default</name>'
        '<questions><question id="1"><name>Q1</name><questiontext>What is a system?</questiontext><answers>'
        f'<answer id="1"><answertext>{SECRET_ANSWER}</answertext><fraction>1.0</fraction><feedback>{SECRET_FEEDBACK}</feedback></answer>'
        "</answers></question></questions></question_category></question_categories>"
    ).encode("utf-8")
    if inject_doctype:
        entries["moodle_backup.xml"] = entries["moodle_backup.xml"].replace(
            b"<moodle_backup>", b'<!DOCTYPE moodle_backup [<!ENTITY lol "lol">]><moodle_backup>', 1
        )
    return entries


# ----------------------------------------------------------------------------- archive writers
def tar_gz(entries: list[tuple[str, bytes | str | None, str]]) -> bytes:
    """entries: (name, data or link target, kind) with kind in file|dir|symlink|hardlink|fifo."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for name, data, kind in entries:
            info = tarfile.TarInfo(name)
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mode = 0o644
            if kind == "file":
                payload = data if isinstance(data, bytes) else b""
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
            elif kind == "dir":
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                archive.addfile(info)
            elif kind in ("symlink", "hardlink"):
                info.type = tarfile.SYMTYPE if kind == "symlink" else tarfile.LNKTYPE
                info.linkname = str(data or "target")
                archive.addfile(info)
            elif kind == "fifo":
                info.type = tarfile.FIFOTYPE
                archive.addfile(info)
            else:
                raise ValueError(kind)
    return gzip.compress(raw.getvalue(), mtime=0)


def mbz(entries: dict[str, bytes]) -> bytes:
    return tar_gz([(name, data, "file") for name, data in sorted(entries.items())])


def zip_bytes(entries: list[tuple[str, bytes, int]], compress: int = zipfile.ZIP_DEFLATED) -> bytes:
    """entries: (name, data, unix mode incl. type bits, or 0).

    ``ZipFile.writestr(ZipInfo, ...)`` ignores the archive's default compression and uses the ZipInfo's own
    ``compress_type`` (STORED unless set), so it must be set here: an earlier version of this helper silently
    produced STORED entries, which made the "compression bomb" test vacuous."""
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w", compress) as archive:
        for name, data, mode in entries:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = compress
            info.external_attr = mode << 16
            archive.writestr(info, data)
    return raw.getvalue()

"""Stage 4: the Common Intermediate Model (CIM): source-neutral, in memory.

Adapters (only Moodle today) fill it; the emitter turns it into a package. Nothing here knows about
Moodle or about the package layout.
"""

from dataclasses import dataclass, field
from pathlib import Path

SEVERITIES = ("info", "warning", "error")


@dataclass
class Rights:
    """Only what the operator supplied. The converter never fills these in itself."""

    licence: str | None = None
    licenceUrl: str | None = None  # noqa: N815 - JSON field name
    rightsHolder: str | None = None  # noqa: N815
    attribution: str | None = None
    grantReference: str | None = None  # noqa: N815
    grantScope: str | None = None  # noqa: N815

    def as_dict(self) -> dict[str, str]:
        return {k: v for k, v in self.__dict__.items() if v}


@dataclass
class CimFile:
    """One distinct file (by content and extension). ``out_path`` is set by the emitter."""

    uid: str
    source_path: Path
    original_filename: str
    extension: str
    category: str  # document | video | image | other
    media_type: str
    size: int
    sha256: str
    source_licence: str | None
    source_ref: str  # e.g. "file:123"
    out_path: str | None = None


@dataclass
class CimResource:
    kind: str  # file | link
    title: str
    file: CimFile | None = None
    url: str | None = None
    primary: bool = False
    downloadable: bool = False
    embedded_image: bool = False  # referenced from the lesson Markdown
    provider: str | None = None
    resource_type: str = "reference"  # video | reading | reference | diagram | attachment | image
    source_ref: str | None = None


@dataclass
class CimLesson:
    title: str
    type: str  # text | document | video | link
    body: str  # Markdown; image placeholders are PH_OPEN + uid + PH_CLOSE
    resources: list[CimResource] = field(default_factory=list)
    source_ref: str = ""
    source_type: str = ""
    description: str | None = None
    key: str | None = None  # set by the emitter


@dataclass
class CimSection:
    title: str
    lessons: list[CimLesson]
    source_ref: str
    description: str | None = None
    key: str | None = None


@dataclass
class CimModule:
    title: str
    sections: list[CimSection]
    source_ref: str
    description: str | None = None
    key: str | None = None


@dataclass
class Unsupported:
    activity_type: str
    activity_id: str
    title: str
    source_section: str
    reason: str
    severity: str
    action: str
    detail: str | None = None

    def as_dict(self) -> dict[str, str]:
        out = {
            "activityType": self.activity_type,
            "activityId": self.activity_id,
            "title": self.title,
            "sourceSection": self.source_section,
            "reason": self.reason,
            "severity": self.severity,
            "recommendedAction": self.action,
        }
        if self.detail:
            out["detail"] = self.detail
        return out


@dataclass
class ItemRecord:
    """Every discovered activity (and section summary) appears here exactly once."""

    source_ref: str
    source_type: str
    title: str
    source_section: str
    status: str  # converted | partial | unsupported
    lessons: list[CimLesson] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    # learner content that was in the source item but did not reach the package (missing/rejected media,
    # dropped references, ...). Any entry makes a converted item "partial"; it is never silently empty.
    losses: list[str] = field(default_factory=list)
    loss_count: int = 0


@dataclass
class CimCourse:
    title: str
    code: str
    description: str | None
    modules: list[CimModule]
    source: dict[str, object]
    rights: Rights | None
    unsupported: list[Unsupported] = field(default_factory=list)
    records: list[ItemRecord] = field(default_factory=list)
    warnings: list[dict[str, str]] = field(default_factory=list)
    files: dict[str, CimFile] = field(default_factory=dict)  # uid -> file, first-use order
    file_stats: dict[str, object] = field(default_factory=dict)
    # backup-level problems (e.g. files.xml absent) that make the whole conversion incomplete
    structure_issues: list[dict[str, str]] = field(default_factory=list)
    privacy: dict[str, object] = field(default_factory=dict)  # counters only, never the personal data itself
    identifier_findings: list[dict[str, object]] = field(default_factory=list)  # {id, kind, where, inCode}: possible identifiers, values never kept

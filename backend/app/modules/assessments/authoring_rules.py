"""Pure rules for assessment authoring (no database; unit-tested): presets, schemas, readiness."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import Field, model_validator

from app.core.errors import ValidationFailedError
from app.core.schemas import StrictRequest

AssessmentType = Literal[
    "practice_quiz",
    "graded_quiz",
    "timed_test",
    "examination",
    "aptitude",
    "reasoning",
    "grammar",
    "module_assessment",
    "final_assessment",
    "competency",
]
Calculator = Literal["off", "basic", "scientific"]
ReviewPolicy = Literal["score_only", "after_deadline", "immediately"]

# Defaults a faculty member can override. Applied only to fields the request did not send.
_BASE: dict[str, Any] = {
    "duration_minutes": None,
    "max_attempts": 1,
    "pass_percent": None,
    "negative_marking": 0,
    "calculator": "off",
    "shuffle_questions": False,
    "shuffle_options": False,
    "review_policy": "score_only",
    "allow_back_sections": False,
    "proctoring": {
        "enabled": False,
        "fullscreen": False,
        "block_clipboard": False,
        "block_context_menu": False,
        "detect_tab_switch": False,
        "max_violations": 3,
    },
}
_STRICT = {
    "enabled": True,
    "fullscreen": True,
    "block_clipboard": True,
    "block_context_menu": True,
    "detect_tab_switch": True,
    "max_violations": 3,
}

PRESETS: dict[str, dict[str, Any]] = {
    "practice_quiz": {
        "label": "Practice quiz",
        "hint": "Unlimited-feel practice, answers shown right away.",
        "max_attempts": 5,
        "review_policy": "immediately",
        "shuffle_options": True,
    },
    "graded_quiz": {
        "label": "Graded quiz",
        "hint": "Short graded check, one or two attempts.",
        "duration_minutes": 20,
        "max_attempts": 2,
        "pass_percent": 40,
        "review_policy": "after_deadline",
        "shuffle_options": True,
    },
    "timed_test": {
        "label": "Timed test",
        "hint": "Strict timer, shuffled.",
        "duration_minutes": 45,
        "pass_percent": 40,
        "review_policy": "after_deadline",
        "shuffle_questions": True,
        "shuffle_options": True,
    },
    "examination": {
        "label": "Examination",
        "hint": "Proctored, one attempt, score only.",
        "duration_minutes": 90,
        "pass_percent": 40,
        "review_policy": "score_only",
        "shuffle_questions": True,
        "shuffle_options": True,
        "proctoring": _STRICT,
    },
    "aptitude": {
        "label": "Aptitude test",
        "hint": "Calculator on, negative marking optional.",
        "duration_minutes": 60,
        "pass_percent": 50,
        "calculator": "scientific",
        "review_policy": "after_deadline",
        "shuffle_questions": True,
        "shuffle_options": True,
    },
    "reasoning": {
        "label": "Logical & verbal reasoning",
        "hint": "Passage-based questions.",
        "duration_minutes": 40,
        "pass_percent": 50,
        "review_policy": "after_deadline",
        "shuffle_options": True,
    },
    "grammar": {
        "label": "Grammar test",
        "hint": "Fill-in-the-blank and MCQ.",
        "duration_minutes": 30,
        "pass_percent": 50,
        "review_policy": "after_deadline",
        "shuffle_options": True,
    },
    "module_assessment": {
        "label": "Module assessment",
        "hint": "End of a module.",
        "duration_minutes": 45,
        "max_attempts": 2,
        "pass_percent": 50,
        "review_policy": "after_deadline",
    },
    "final_assessment": {
        "label": "Final assessment",
        "hint": "End of a course; proctored.",
        "duration_minutes": 120,
        "pass_percent": 50,
        "review_policy": "score_only",
        "shuffle_questions": True,
        "shuffle_options": True,
        "proctoring": _STRICT,
    },
    "competency": {
        "label": "Competency assessment",
        "hint": "Pass/fail skill check.",
        "duration_minutes": 60,
        "max_attempts": 3,
        "pass_percent": 70,
        "review_policy": "after_deadline",
    },
}


def preset_defaults(atype: str) -> dict[str, Any]:
    """Settings for a new assessment of this type (base defaults, then the type's preset)."""
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in _BASE.items()}
    for k, v in PRESETS[atype].items():
        if k not in ("label", "hint"):
            out[k] = dict(v) if isinstance(v, dict) else v
    return out


class ProctoringIn(StrictRequest):
    enabled: bool = False
    fullscreen: bool = False
    block_clipboard: bool = False
    block_context_menu: bool = False
    detect_tab_switch: bool = False
    max_violations: int = Field(default=3, ge=1, le=20)


class SettingsBody(StrictRequest):
    title: str = Field(min_length=1, max_length=200)
    instructions: str | None = Field(default=None, max_length=8000)
    open_at: datetime | None = None
    close_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    max_attempts: int = Field(default=1, ge=1, le=20)
    pass_percent: float | None = Field(default=None, ge=0, le=100)
    # fraction of a question's marks deducted for a wrong objective answer (0 = none)
    negative_marking: float = Field(default=0, ge=0, le=1)
    calculator: Calculator = "off"
    shuffle_questions: bool = False
    shuffle_options: bool = False
    review_policy: ReviewPolicy = "score_only"
    # timed assessments: may a student return to an earlier section that still has time?
    allow_back_sections: bool = False
    proctoring: ProctoringIn = Field(default_factory=ProctoringIn)

    @model_validator(mode="after")
    def _window(self) -> "SettingsBody":
        check_window(self.open_at, self.close_at)
        return self


class AssessmentCreate(StrictRequest):
    """Only ``title`` and ``atype`` are required; every other omitted field takes the type's preset."""

    title: str = Field(min_length=1, max_length=200)
    atype: AssessmentType
    course_id: uuid.UUID | None = None
    instructions: str | None = Field(default=None, max_length=8000)
    open_at: datetime | None = None
    close_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    max_attempts: int | None = Field(default=None, ge=1, le=20)
    pass_percent: float | None = Field(default=None, ge=0, le=100)
    negative_marking: float | None = Field(default=None, ge=0, le=1)
    calculator: Calculator | None = None
    shuffle_questions: bool | None = None
    shuffle_options: bool | None = None
    review_policy: ReviewPolicy | None = None
    allow_back_sections: bool | None = None
    proctoring: ProctoringIn | None = None

    @model_validator(mode="after")
    def _window(self) -> "AssessmentCreate":
        check_window(self.open_at, self.close_at)
        return self


class AssessmentUpdate(SettingsBody):
    version: int


class ItemIn(StrictRequest):
    kind: Literal["fixed", "pool"]
    # fixed
    question_id: uuid.UUID | None = None
    # fixed: optional override of the question's own marks; pool: marks for EACH picked question
    marks: float | None = Field(default=None, gt=0, le=1000)
    # pool
    bank_id: uuid.UUID | None = None
    pick_count: int | None = Field(default=None, ge=1, le=200)
    difficulty: Literal["easy", "medium", "hard"] | None = None
    tags: list[str] = Field(default_factory=list, max_length=10)
    qtype: str | None = Field(default=None, max_length=30)
    # Optional time limit for this question (a pool: for EACH picked question). 10 s .. 24 h.
    time_limit_seconds: int | None = Field(default=None, ge=10, le=86400)

    @model_validator(mode="after")
    def _shape(self) -> "ItemIn":
        if self.kind == "fixed":
            if self.question_id is None:
                raise _fail("items", "Choose a question")
            if self.bank_id or self.pick_count:
                raise _fail("items", "A fixed question cannot have pool settings")
        else:
            if self.bank_id is None or self.pick_count is None:
                raise _fail("items", "A pool needs a bank and how many questions to pick")
            if self.marks is None:
                raise _fail("items", "A pool needs the marks for each picked question")
            if self.question_id:
                raise _fail("items", "A pool cannot name a single question")
        return self


class SectionIn(StrictRequest):
    title: str = Field(min_length=1, max_length=160)
    instructions: str | None = Field(default=None, max_length=4000)
    # Optional time limit for the whole section, in minutes.
    time_limit_minutes: int | None = Field(default=None, ge=1, le=1440)
    # Only matters when a question in this section has its own time; false = forward only.
    allow_back_questions: bool = False
    items: list[ItemIn] = Field(default_factory=list, max_length=300)


class StructureIn(StrictRequest):
    sections: list[SectionIn] = Field(max_length=20)
    version: int


class AudienceIn(StrictRequest):
    batch_ids: list[uuid.UUID] = Field(default_factory=list, max_length=200)
    section_ids: list[uuid.UUID] = Field(default_factory=list, max_length=500)


class PublishIn(StrictRequest):
    version: int


class SetStatusIn(StrictRequest):
    version: int


def _fail(field: str, message: str) -> ValidationFailedError:
    return ValidationFailedError(
        "Invalid assessment", details=[{"field": field, "message": message}]
    )


def check_window(open_at: datetime | None, close_at: datetime | None) -> None:
    if open_at and close_at and close_at <= open_at:
        raise _fail("closeAt", "The closing time must be after the opening time")


def item_marks(kind: str, marks: Any, version_marks: Any, pick_count: int | None) -> float:
    """Total marks one item contributes (fixed: override or the question's own; pool: N x each)."""
    if kind == "pool":
        return float(marks or 0) * int(pick_count or 0)
    return float(marks if marks is not None else version_marks or 0)


def publish_issues(
    *,
    title: str,
    open_at: datetime | None,
    close_at: datetime | None,
    duration_minutes: int | None,
    audience_count: int,
    sections: list[dict[str, Any]],
    now: datetime,
) -> list[str]:
    """Reasons an assessment cannot be published yet (empty = ready).

    ``sections`` = ``[{"title", "items": [{"kind", "marks", "inactive", "eligible", "pick_count"}]}]``
    where ``inactive`` marks an archived/missing fixed question and ``eligible`` is the number of
    active questions a pool can currently draw from.
    """
    issues: list[str] = []
    if not title.strip():
        issues.append("Add a title.")
    if audience_count == 0:
        issues.append("Choose at least one batch or section that can take it.")
    if close_at is not None and close_at <= now:
        issues.append("The closing time is already in the past.")
    if close_at is not None and open_at is not None and close_at <= open_at:
        issues.append("The closing time must be after the opening time.")
    section_limits = [int(s["time_limit_minutes"]) for s in sections if s.get("time_limit_minutes")]
    section_sum = sum(section_limits)
    if duration_minutes is not None and section_sum > duration_minutes:
        issues.append(
            f"The section time limits add up to {section_sum} min, which is more than the "
            f"overall duration of {duration_minutes} min. Raise the duration or shorten a section."
        )
    # With no overall duration the timed sections define how long the assessment can run.
    effective = duration_minutes if duration_minutes is not None else (section_sum or None)
    if open_at is not None and close_at is not None and effective is not None:
        if (close_at - open_at).total_seconds() < effective * 60:
            if duration_minutes is not None:
                issues.append(
                    "The window between opening and closing is shorter than the duration."
                )
            else:
                issues.append(
                    "The window between opening and closing is shorter than the combined "
                    "section time limits."
                )
    total = 0.0
    count = 0
    for s in sections:
        if not s["items"]:
            issues.append(f"Section “{s['title']}” has no questions.")
        limit_min = s.get("time_limit_minutes")
        for it in s["items"]:
            q_limit = it.get("time_limit_seconds")
            if limit_min and q_limit and q_limit > int(limit_min) * 60:
                issues.append(
                    f"In section “{s['title']}” a question time limit is longer than the "
                    f"section's own {limit_min} min limit."
                )
            count += 1
            total += float(it.get("total", 0))
            if it["kind"] == "fixed" and it.get("inactive"):
                issues.append("A selected question is archived or missing; remove or replace it.")
            if it["kind"] == "pool" and it["eligible"] < it["pick_count"]:
                issues.append(
                    f"A pool asks for {it['pick_count']} questions but only {it['eligible']} match."
                )
    if count == 0:
        issues.append("Add at least one question.")
    elif total <= 0:
        issues.append("Total marks must be greater than zero.")
    return issues

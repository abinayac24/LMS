"""Pure validation of question content (no database, unit-tested)."""

import re
from typing import Any, Literal

from pydantic import Field

from app.core.errors import ValidationFailedError
from app.core.schemas import CamelModel, StrictRequest

QuestionType = Literal[
    "single_mcq", "multi_mcq", "true_false", "fill_blank", "short_answer", "descriptive"
]
Difficulty = Literal["easy", "medium", "hard"]

OBJECTIVE_OPTION_TYPES = {"single_mcq", "multi_mcq", "true_false"}
MAX_OPTIONS = 10
MAX_BLANKS = 10
MAX_ACCEPTED = 20
TRUE_FALSE_OPTIONS = ("True", "False")
_BLANK = re.compile(r"_{3,}|\{\{\s*\d*\s*\}\}")


class QuestionBody(StrictRequest):
    qtype: QuestionType
    stem: str = Field(min_length=1, max_length=8000)
    passage: str | None = Field(default=None, max_length=12000)
    difficulty: Difficulty = "medium"
    topic: str | None = Field(default=None, max_length=120)
    tags: list[str] = Field(default_factory=list, max_length=20)
    marks: float = Field(default=1, gt=0, le=1000)
    options: list[str] = Field(default_factory=list, max_length=MAX_OPTIONS)
    # correct option positions (0-based) for the option types
    correct: list[int] = Field(default_factory=list, max_length=MAX_OPTIONS)
    # fill_blank: one entry per blank; short_answer: a single entry
    answers: list[list[str]] = Field(default_factory=list, max_length=MAX_BLANKS)
    case_sensitive: bool = False
    numeric: bool = False
    tolerance: float = Field(default=0, ge=0, le=1_000_000)
    explanation: str | None = Field(default=None, max_length=8000)
    # descriptive: guidance for the grader (never shown to a learner before review)
    rubric: str | None = Field(default=None, max_length=4000)


class QuestionCreate(QuestionBody):
    pass


class QuestionUpdate(QuestionBody):
    version: int


def _fail(field: str, message: str) -> ValidationFailedError:
    return ValidationFailedError("Invalid question", details=[{"field": field, "message": message}])


def normalise(body: QuestionBody) -> tuple[list[str], dict[str, Any]]:
    """Return ``(options, key)`` for storage, or raise ``ValidationFailedError``.

    ``key`` never contains the stem or options; it is what grading reads.
    """
    qtype = body.qtype
    tags = sorted({t.strip().lower() for t in body.tags if t.strip()})
    if any(len(t) > 40 for t in tags):
        raise _fail("tags", "A tag can have at most 40 characters")
    body.tags = tags

    if qtype in OBJECTIVE_OPTION_TYPES:
        options = [o.strip() for o in body.options]
        if qtype == "true_false":
            options = list(TRUE_FALSE_OPTIONS)
        if len(options) < 2:
            raise _fail("options", "At least two options are required")
        if any(not o for o in options):
            raise _fail("options", "An option cannot be empty")
        if len({o.lower() for o in options}) != len(options):
            raise _fail("options", "Options must be different from each other")
        correct = sorted(set(body.correct))
        if any(c < 0 or c >= len(options) for c in correct):
            raise _fail("correct", "A correct answer points at an option that does not exist")
        if qtype == "multi_mcq":
            if len(correct) < 1:
                raise _fail("correct", "Select at least one correct option")
        elif len(correct) != 1:
            raise _fail("correct", "Select exactly one correct option")
        return options, {"correct": correct}

    if body.options or body.correct:
        raise _fail("options", "This question type has no options")

    if qtype == "fill_blank":
        blanks = len(_BLANK.findall(body.stem))
        if blanks == 0:
            raise _fail("stem", "Mark each blank with ___ (three underscores) in the question")
        if blanks > MAX_BLANKS:
            raise _fail("stem", f"At most {MAX_BLANKS} blanks are supported")
        if len(body.answers) != blanks:
            raise _fail("answers", f"Provide accepted answers for each of the {blanks} blank(s)")
    elif qtype == "short_answer":
        if len(body.answers) != 1:
            raise _fail("answers", "Provide the accepted answers")
    else:  # descriptive
        if body.answers:
            raise _fail("answers", "A descriptive question has no accepted answers")
        return [], {"rubric": (body.rubric or "").strip()}

    cleaned: list[list[str]] = []
    for i, group in enumerate(body.answers):
        values = [a.strip() for a in group if a.strip()]
        if not values:
            raise _fail("answers", f"Blank {i + 1} needs at least one accepted answer")
        if len(values) > MAX_ACCEPTED or any(len(v) > 300 for v in values):
            raise _fail("answers", "Too many or too long accepted answers")
        if body.numeric:
            for v in values:
                try:
                    float(v)
                except ValueError as exc:
                    raise _fail("answers", f"{v!r} is not a number") from exc
        cleaned.append(values)
    return [], {
        "answers": cleaned,
        "caseSensitive": body.case_sensitive,
        "numeric": body.numeric,
        "tolerance": body.tolerance if body.numeric else 0,
    }


class StaffQuestionOut(CamelModel):
    """Staff view of a question including its key. NEVER used on a learner route."""

    id: str
    bank_id: str
    status: str
    version: int
    version_no: int
    qtype: str
    stem: str
    passage: str | None = None
    difficulty: str
    topic: str | None = None
    tags: list[str]
    marks: float
    options: list[str]
    key: dict[str, Any]
    explanation: str | None = None
    created_at: str
    updated_at: str


def count_blanks(stem: str) -> int:
    """Number of blanks in a fill-in-the-blank stem (same rule as ``normalise``)."""
    return len(_BLANK.findall(stem))

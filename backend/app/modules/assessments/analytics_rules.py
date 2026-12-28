"""Pure statistics for the assessment analytics (Phase 7; no database, unit-tested).

Population: every finished attempt that has no answer still waiting for a human, so each total is final.
Difficulty (``p``) is the average share of the marks students earned on a question (1.0 = everyone got full
marks). Discrimination (``d``) is ``p`` of the top 27% of students minus ``p`` of the bottom 27%, ranked by
their total score; it needs ``MIN_FOR_DISCRIMINATION`` attempts to mean anything and is ``None`` below that.
"""

import math
from dataclasses import dataclass, field
from typing import Any

MIN_FOR_DISCRIMINATION = 10
GROUP_SHARE = 0.27
TOO_EASY = 0.90
TOO_HARD = 0.20
WEAK_DISCRIMINATION = 0.20
CHOICE_TYPES = ("single_mcq", "multi_mcq", "true_false")


@dataclass(frozen=True)
class Response:
    """One student's result on one question."""

    total_percent: float  # that student's overall score, used only to rank them
    marks: float
    max_marks: float
    answered: bool
    correct: bool | None
    choice: tuple[int, ...] = ()


@dataclass
class ItemStats:
    attempts: int = 0
    answered_percent: float = 0.0
    correct_percent: float | None = None
    difficulty: float | None = None
    discrimination: float | None = None
    average_marks: float = 0.0
    flags: list[str] = field(default_factory=list)


def describe(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"mean": None, "median": None, "stdev": None, "min": None, "max": None}
    s = sorted(values)
    n = len(s)
    mean = sum(s) / n
    median = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    stdev = math.sqrt(sum((v - mean) ** 2 for v in s) / n)
    return {
        "mean": round(mean, 1),
        "median": round(median, 1),
        "stdev": round(stdev, 1),
        "min": round(s[0], 1),
        "max": round(s[-1], 1),
    }


def histogram(percents: list[float], width: int = 10) -> list[dict[str, Any]]:
    """Ten buckets 0-10 ... 90-100 (100 falls in the last one)."""
    buckets = 100 // width
    counts = [0] * buckets
    for p in percents:
        counts[min(buckets - 1, max(0, int(p // width)))] += 1
    return [{"from": i * width, "to": (i + 1) * width, "count": c} for i, c in enumerate(counts)]


def _p(rs: list[Response]) -> float:
    earned = sum(max(0.0, r.marks) for r in rs)
    possible = sum(r.max_marks for r in rs)
    return earned / possible if possible else 0.0


def item_stats(rs: list[Response], *, manual: bool = False) -> ItemStats:
    out = ItemStats(attempts=len(rs))
    if not rs:
        return out
    out.answered_percent = round(100 * sum(1 for r in rs if r.answered) / len(rs), 1)
    out.average_marks = round(sum(r.marks for r in rs) / len(rs), 2)
    out.difficulty = round(_p(rs), 3)
    if not manual:
        decided = [r for r in rs if r.correct is not None]
        if decided:
            out.correct_percent = round(
                100 * sum(1 for r in decided if r.correct) / len(decided), 1
            )
    if len(rs) >= MIN_FOR_DISCRIMINATION:
        ranked = sorted(rs, key=lambda r: r.total_percent, reverse=True)
        k = max(1, round(GROUP_SHARE * len(ranked)))
        out.discrimination = round(_p(ranked[:k]) - _p(ranked[-k:]), 3)
    if out.difficulty >= TOO_EASY and len(rs) >= MIN_FOR_DISCRIMINATION:
        out.flags.append("too_easy")
    if out.difficulty <= TOO_HARD and len(rs) >= MIN_FOR_DISCRIMINATION:
        out.flags.append("too_hard")
    if out.discrimination is not None:
        if out.discrimination < 0:
            out.flags.append("negative_discrimination")
        elif out.discrimination < WEAK_DISCRIMINATION and "too_easy" not in out.flags:
            out.flags.append("weak_discrimination")
    if out.answered_percent < 50 and len(rs) >= MIN_FOR_DISCRIMINATION:
        out.flags.append("often_skipped")
    return out


def distractors(
    rs: list[Response], options: list[tuple[int, str]], correct: set[int]
) -> list[dict[str, Any]]:
    """How often each option was picked, and whether the strongest students avoided the wrong ones."""
    n = len(rs)
    ranked = sorted(rs, key=lambda r: r.total_percent, reverse=True)
    k = max(1, round(GROUP_SHARE * n)) if n else 0
    top, bottom = ranked[:k], ranked[-k:] if k else []
    out = []
    for pos, text in options:
        picked = [r for r in rs if pos in r.choice]
        out.append(
            {
                "position": pos,
                "text": text,
                "correct": pos in correct,
                "picked": len(picked),
                "pickedPercent": round(100 * len(picked) / n, 1) if n else 0.0,
                "pickedByTop": sum(1 for r in top if pos in r.choice),
                "pickedByBottom": sum(1 for r in bottom if pos in r.choice),
                "unused": n >= MIN_FOR_DISCRIMINATION and pos not in correct and not picked,
            }
        )
    return out

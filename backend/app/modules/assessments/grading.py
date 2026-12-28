"""Pure auto-grading and paper building (no database, unit-tested).

Answer shapes (what the learner sends and ``attempt_answers.answer`` stores):

* ``single_mcq`` / ``true_false`` / ``multi_mcq``: ``{"choice": [<original option position>, ...]}``
* ``fill_blank``: ``{"blanks": ["...", ...]}`` (one entry per blank, in order)
* ``short_answer`` / ``descriptive``: ``{"text": "..."}``

The key shapes are produced by ``rules.normalise``. A descriptive answer is never auto-graded.
"""

import random
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

MAX_TEXT = 20000
_WS = re.compile(r"\s+")


@dataclass(frozen=True)
class Graded:
    marks: float
    status: str  # "auto" | "pending_manual"
    correct: bool | None  # None when not decidable (manual / unanswered partial)


def _norm(text: str, case_sensitive: bool) -> str:
    t = unicodedata.normalize("NFKC", text).strip()
    t = _WS.sub(" ", t)
    return t if case_sensitive else t.casefold()


def _blank_ok(value: str, accepted: list[str], key: dict[str, Any]) -> bool:
    if not value.strip():
        return False
    if key.get("numeric"):
        try:
            got = float(value.strip())
        except ValueError:
            return False
        tol = float(key.get("tolerance") or 0)
        for a in accepted:
            try:
                if abs(got - float(a)) <= tol:
                    return True
            except ValueError:
                continue
        return False
    cs = bool(key.get("caseSensitive"))
    got_n = _norm(value, cs)
    return any(got_n == _norm(a, cs) for a in accepted)


def answered(answer: dict[str, Any] | None) -> bool:
    if not answer:
        return False
    if answer.get("choice"):
        return True
    if any(str(b).strip() for b in answer.get("blanks") or []):
        return True
    return bool(str(answer.get("text") or "").strip())


def grade(
    qtype: str,
    key: dict[str, Any],
    answer: dict[str, Any] | None,
    marks: float,
    negative: float,
) -> Graded:
    """Marks for one answer. ``negative`` is the fraction of the question's marks lost for a wrong one."""
    if qtype == "descriptive":
        return Graded(0.0, "pending_manual", None)
    if not answered(answer):
        return Graded(0.0, "auto", False)
    assert answer is not None
    penalty = -round(marks * negative, 2)

    if qtype in ("single_mcq", "true_false", "multi_mcq"):
        correct = {int(c) for c in key.get("correct", [])}
        chosen = {int(c) for c in answer.get("choice") or []}
        if qtype != "multi_mcq":
            if chosen == correct:
                return Graded(marks, "auto", True)
            return Graded(penalty, "auto", False)
        hits = len(chosen & correct)
        wrong = len(chosen - correct)
        if chosen == correct:
            return Graded(marks, "auto", True)
        fraction = max(0.0, (hits - wrong) / len(correct)) if correct else 0.0
        if fraction == 0:
            return Graded(penalty, "auto", False)
        return Graded(round(marks * fraction, 2), "auto", False)

    if qtype == "fill_blank":
        groups: list[list[str]] = key.get("answers", [])
        given = [str(b) for b in answer.get("blanks") or []]
        given += [""] * (len(groups) - len(given))
        ok = sum(1 for g, v in zip(groups, given, strict=False) if _blank_ok(v, g, key))
        if ok == len(groups):
            return Graded(marks, "auto", True)
        if ok == 0:
            return Graded(penalty, "auto", False)
        return Graded(round(marks * ok / len(groups), 2), "auto", False)

    if qtype == "short_answer":
        accepted = key.get("answers", [[]])[0]
        if _blank_ok(str(answer.get("text") or ""), accepted, key):
            return Graded(marks, "auto", True)
        return Graded(penalty, "auto", False)

    return Graded(0.0, "pending_manual", None)


def clean_answer(
    qtype: str, answer: dict[str, Any], n_options: int, n_blanks: int
) -> dict[str, Any]:
    """Whitelist and bound an incoming answer; unknown keys are dropped. Raises ``ValueError``."""
    if qtype in ("single_mcq", "true_false", "multi_mcq"):
        raw = answer.get("choice", [])
        if not isinstance(raw, list) or not all(
            isinstance(c, int) and not isinstance(c, bool) for c in raw
        ):
            raise ValueError("choice must be a list of option positions")
        choice = sorted(set(raw))
        if any(c < 0 or c >= n_options for c in choice):
            raise ValueError("choice points at an option that does not exist")
        if qtype != "multi_mcq" and len(choice) > 1:
            raise ValueError("choose one option")
        return {"choice": choice}
    if qtype == "fill_blank":
        raw = answer.get("blanks", [])
        if (
            not isinstance(raw, list)
            or len(raw) > n_blanks
            or not all(isinstance(b, str) for b in raw)
        ):
            raise ValueError("blanks must be a list of text")
        if any(len(b) > 300 for b in raw):
            raise ValueError("an answer is too long")
        return {"blanks": raw}
    text = answer.get("text", "")
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise ValueError("text is too long")
    return {"text": text}


def build_paper(
    sections: list[dict[str, Any]],
    items: list[dict[str, Any]],
    versions: dict[str, dict[str, Any]],
    *,
    shuffle_questions: bool,
    shuffle_options: bool,
    seed: str,
    allow_back_sections: bool = False,
) -> dict[str, Any]:
    """Freeze one attempt's paper, deterministic for a seed.

    ``items``: ``{"kind","section_id","position","version_id"|None,"marks","pick_count","pinned":[ids]}``.
    ``versions``: ``{version_id: {"qtype","n_options"}}``. Pool picks and orderings come from ``seed``.
    """
    rng = random.Random(seed)  # noqa: S311 - deterministic shuffle, not security
    by_section: dict[str, list[dict[str, Any]]] = {s["id"]: [] for s in sections}
    for it in sorted(items, key=lambda i: i["position"]):
        if it["kind"] == "fixed":
            picked = [(it["version_id"], it["marks"])]
        else:
            pool = list(it["pinned"] or [])
            pool.sort()
            picked = [(v, it["marks"]) for v in rng.sample(pool, min(it["pick_count"], len(pool)))]
        for vid, marks in picked:
            info = versions[str(vid)]
            order = list(range(info["n_options"]))
            if shuffle_options and info["qtype"] in ("single_mcq", "multi_mcq"):
                rng.shuffle(order)
            entry: dict[str, Any] = {
                "versionId": str(vid),
                "qtype": info["qtype"],
                "nBlanks": info.get("n_blanks", 0),
                "marks": float(marks),
                "optionOrder": order,
            }
            if it.get("time_limit_sec"):  # frozen: later edits never change a running attempt
                entry["timeLimitSec"] = int(it["time_limit_sec"])
            by_section[it["section_id"]].append(entry)
    out_sections = []
    for s in sections:
        qs = by_section[s["id"]]
        if shuffle_questions:
            rng.shuffle(qs)
        section: dict[str, Any] = {
            "id": s["id"],
            "title": s["title"],
            "instructions": s.get("instructions"),
            "questions": qs,
        }
        if s.get("time_limit_sec"):
            section["timeLimitSec"] = int(s["time_limit_sec"])
        if s.get("allow_back_questions"):  # frozen with the limits (see ``timing_rules``)
            section["backQuestions"] = True
        out_sections.append(section)
    paper: dict[str, Any] = {"sections": out_sections}
    if allow_back_sections:
        paper["navigation"] = {"backSections": True}
    return paper

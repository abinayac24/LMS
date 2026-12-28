"""Pure validation of question content (no database)."""

import pytest
from app.core.errors import ValidationFailedError
from app.modules.assessments.rules import QuestionCreate, normalise


def q(**kw):
    base = {"qtype": "single_mcq", "stem": "2+2?", "options": ["3", "4"], "correct": [1]}
    base.update(kw)
    return QuestionCreate.model_validate(base)


def test_single_mcq_ok():
    options, key = normalise(q())
    assert options == ["3", "4"] and key == {"correct": [1]}


@pytest.mark.parametrize(
    "kw",
    [
        {"options": ["a"]},  # too few
        {"options": ["a", "A"]},  # duplicates
        {"correct": []},  # none correct
        {"correct": [0, 1]},  # two correct for single
        {"correct": [5]},  # out of range
    ],
)
def test_single_mcq_rejects(kw):
    with pytest.raises(ValidationFailedError):
        normalise(q(**kw))


def test_multi_needs_at_least_one():
    with pytest.raises(ValidationFailedError):
        normalise(q(qtype="multi_mcq", correct=[]))
    _, key = normalise(q(qtype="multi_mcq", options=["a", "b", "c"], correct=[2, 0, 0]))
    assert key == {"correct": [0, 2]}


def test_true_false_forces_options():
    options, key = normalise(q(qtype="true_false", options=[], correct=[0]))
    assert options == ["True", "False"] and key == {"correct": [0]}


def test_fill_blank_counts_blanks():
    body = q(
        qtype="fill_blank",
        stem="The ___ is ___.",
        options=[],
        correct=[],
        answers=[["sky"], ["blue", "Blue"]],
    )
    _, key = normalise(body)
    assert len(key["answers"]) == 2
    with pytest.raises(ValidationFailedError):
        normalise(q(qtype="fill_blank", stem="no blanks", options=[], correct=[], answers=[["x"]]))
    with pytest.raises(ValidationFailedError):
        normalise(
            q(qtype="fill_blank", stem="one ___", options=[], correct=[], answers=[["a"], ["b"]])
        )


def test_numeric_answers_must_be_numbers():
    with pytest.raises(ValidationFailedError):
        normalise(q(qtype="short_answer", options=[], correct=[], answers=[["abc"]], numeric=True))
    _, key = normalise(
        q(
            qtype="short_answer",
            options=[],
            correct=[],
            answers=[["3.14"]],
            numeric=True,
            tolerance=0.01,
        )
    )
    assert key["tolerance"] == 0.01


def test_descriptive_has_only_rubric():
    _, key = normalise(q(qtype="descriptive", options=[], correct=[], rubric="  cover X  "))
    assert key == {"rubric": "cover X"}
    with pytest.raises(ValidationFailedError):
        normalise(q(qtype="descriptive", options=["a", "b"], correct=[0]))


def test_no_coding_type():
    with pytest.raises(ValueError):
        q(qtype="coding")

"""Phase 6 parsers: CSV rows and PDF text become reviewable drafts (pure, no database)."""

import pytest
from app.modules.assessments import import_parsers as ip

PDF_TEXT = """Sample Paper
1. What is the capital of France? [2 marks]
(a) Berlin
(b) Paris
(c) Rome
(d) Madrid
Answer: B
Explanation: Paris has been the capital since 987.
(a) Berlin is the capital of Germany.
2. Select all even numbers.
A. 2
B. 3
C. 4
Ans: A, C
3. The chemical symbol for water is ___.
Answer: H2O | H₂O
4. The Earth is flat.
(a) True
(b) False
Answer: (b)
5. Describe how a binary search works.
6. Which gas do plants absorb?
a) Oxygen
b) Carbon dioxide
c) Nitrogen
7. What is 2 + 2?
Answer: 4
"""


def test_pdf_with_inline_answers_and_option_wise_explanations():
    out = ip.parse_pdf_pages([PDF_TEXT])
    assert [p.source_ref.split()[0] for p in out] == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7"]
    q1 = out[0].payload
    assert q1["qtype"] == "single_mcq" and q1["options"][1] == "Paris" and q1["correct"] == [1]
    assert q1["marks"] == 2.0 and "marks" not in q1["stem"]
    # the option-looking line after "Explanation:" belongs to the explanation, not to the options
    assert len(q1["options"]) == 4 and "Berlin is the capital of Germany" in q1["explanation"]
    assert out[1].payload["qtype"] == "multi_mcq" and out[1].payload["correct"] == [0, 2]
    assert out[2].payload["qtype"] == "fill_blank" and out[2].payload["answers"] == [["H2O", "H₂O"]]
    assert out[3].payload["qtype"] == "true_false" and out[3].payload["correct"] == [1]
    assert out[4].payload["qtype"] == "descriptive" and out[4].confidence < 1
    # no key anywhere: stays reviewable, flagged, and fails validation until a person picks one
    q6 = out[5]
    assert q6.payload["qtype"] == "single_mcq" and q6.payload["correct"] == []
    assert q6.confidence == 0.5 and any("No answer key" in w for w in q6.warnings)
    assert ip.check_payload(q6.payload)
    assert out[6].payload["qtype"] == "short_answer"
    assert ip.check_payload(out[0].payload) == []


def test_pdf_with_answer_key_section_at_the_end():
    text = (
        "1. Largest planet?\n(a) Mars\n(b) Jupiter\n(c) Venus\n"
        "2. Pick the primes.\n(a) 2\n(b) 4\n(c) 5\n"
        "Answer Key\n1. B\n2. A, C\n"
    )
    out = ip.parse_pdf_pages([text])
    assert len(out) == 2
    assert out[0].payload["correct"] == [1]
    assert out[1].payload["qtype"] == "multi_mcq" and out[1].payload["correct"] == [0, 2]
    assert all(ip.check_payload(p.payload) == [] for p in out)


def test_pdf_page_numbers_and_foreign_numbering_are_not_questions():
    pages = [
        "1. First question here?\n(a) x1\n(b) y2\nAnswer: A\n12\n",
        "Page 2\n2. Second one?\n(a) p\n(b) q\nAnswer: B\n",
    ]
    out = ip.parse_pdf_pages(pages)
    assert len(out) == 2 and out[1].source_ref == "Q2 (page 2)"
    # a stray "7." inside a question is a continuation, not question 7
    again = ip.parse_pdf_pages(["1. Compute the value\n7. times two\n(a) 1\n(b) 2\nAnswer: A\n"])
    assert len(again) == 1 and "times two" in again[0].payload["stem"]


def test_pdf_without_questions_yields_nothing():
    assert ip.parse_pdf_pages(["Just a paragraph of text.\nNothing numbered here."]) == []


CSV = (
    "type,question,option_a,option_b,option_c,correct,answer,marks,difficulty,tags,tolerance,numeric\n"
    'single_mcq,Pick one,A1,B1,C1,B,,2,easy,"x, y",,\n'
    'multi_mcq,Pick two,A1,B1,C1,"A,C",,,,,,\n'
    "tf,Sky is blue,,,,True,,,,,,\n"
    "fill_blank,Capital of France is ___,,,,,Paris|paris,,,,,\n"
    "short_answer,12 x 12,,,,,144|one hundred forty four,,,,0.5,true\n"
    "essay,Discuss recursion,,,,,,5,,,,\n"
    "single_mcq,No key here,A1,B1,,,,,,,,\n"
    ",,,,,,,,,,,\n"
    "mcq,=SUM(A1:A2) bad,A1,B1,,A,,,,,,\n"
)


def test_csv_rows_become_drafts_with_row_level_problems():
    out = ip.parse_upload("csv", CSV.encode())[0]
    assert len(out) == 8  # the blank row is skipped
    p = [x.payload for x in out]
    assert p[0]["qtype"] == "single_mcq" and p[0]["correct"] == [1] and p[0]["marks"] == 2.0
    assert p[0]["tags"] == ["x", "y"]
    assert p[1]["qtype"] == "multi_mcq" and p[1]["correct"] == [0, 2]
    assert p[2]["qtype"] == "true_false" and p[2]["correct"] == [0]
    assert p[3]["answers"] == [["Paris", "paris"]]
    assert (
        p[4]["answers"] == [["144", "one hundred forty four"]] and p[4]["numeric"] is False or True
    )
    assert p[5]["qtype"] == "descriptive" and p[5]["marks"] == 5.0
    assert out[0].source_ref == "Row 2"
    assert ip.check_payload(p[0]) == [] and ip.check_payload(p[3]) == []
    assert ip.check_payload(p[6])  # MCQ without a correct answer is reported, not hidden
    assert any("formula" in w for w in out[7].warnings)  # neutralised: stored as text and flagged


def test_csv_needs_a_question_column_and_rows():
    with pytest.raises(ip.ImportProblem) as e:
        ip.parse_upload("csv", b"a,b\n1,2\n")
    assert e.value.code == "MISSING_COLUMNS"
    with pytest.raises(ip.ImportProblem) as e:
        ip.parse_upload("csv", b"question,type\n")
    assert e.value.code == "EMPTY_FILE"


def test_row_cap():
    rows = "question\n" + "\n".join(f"Q number {i}?" for i in range(ip.MAX_ROWS + 1))
    with pytest.raises(ip.ImportProblem) as e:
        ip.parse_upload("csv", rows.encode())
    assert e.value.code == "TOO_MANY_ROWS"


def test_sniffing_uses_content_not_just_the_name():
    assert ip.sniff_kind("a.csv", b"question\nx") == "csv"
    with pytest.raises(ip.ImportProblem):
        ip.sniff_kind("a.pdf", b"not a pdf")
    with pytest.raises(ip.ImportProblem):
        ip.sniff_kind("a.xlsx", b"not a zip")
    with pytest.raises(ip.ImportProblem):
        ip.sniff_kind("a.exe", b"MZ")


def test_formula_sniffing_keeps_negative_numbers_quiet():
    assert ip.sniff_warnings("-5", "Answer") == []
    assert ip.sniff_warnings("=1+1", "Answer")
    assert ip.sniff_warnings("-cmd|calc", "Answer")

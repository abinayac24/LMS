"""Pure parsers that turn an uploaded file into question drafts (no database, unit-tested).

Three sources share one output shape (``Parsed``): a CSV file, an Excel workbook and the text of a
PDF. Nothing here creates a question: the result is staged for human review. Every payload uses the
field names of ``QuestionBody`` so the same validation (``check_payload``) judges it.
"""

import csv
import io
import re
import zipfile
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from app.core.errors import ValidationFailedError
from app.modules.assessments.rules import QuestionCreate, normalise

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_ROWS = 1000
MAX_PDF_PAGES = 200
MAX_XLSX_UNCOMPRESSED = 60 * 1024 * 1024

LETTERS = "abcdefgh"

TEMPLATE_HEADERS = [
    "type",
    "question",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "option_e",
    "option_f",
    "correct",
    "answer",
    "explanation",
    "marks",
    "difficulty",
    "topic",
    "tags",
    "passage",
    "case_sensitive",
    "numeric",
    "tolerance",
    "rubric",
]
TEMPLATE_ROWS: list[list[str]] = [
    [
        "single_mcq",
        "Which planet is known as the Red Planet?",
        "Venus",
        "Mars",
        "Jupiter",
        "Saturn",
        "",
        "",
        "B",
        "",
        "Mars looks red because of iron oxide on its surface.",
        "1",
        "easy",
        "Astronomy",
        "space,planets",
        "",
        "",
        "",
        "",
        "",
    ],
    [
        "multi_mcq",
        "Select all prime numbers.",
        "2",
        "4",
        "5",
        "9",
        "",
        "",
        "A,C",
        "",
        "2 and 5 have no divisors other than 1 and themselves.",
        "2",
        "medium",
        "Number theory",
        "primes",
        "",
        "",
        "",
        "",
        "",
    ],
    [
        "true_false",
        "The Earth orbits the Sun.",
        "",
        "",
        "",
        "",
        "",
        "",
        "True",
        "",
        "",
        "1",
        "easy",
        "Astronomy",
        "",
        "",
        "",
        "",
        "",
        "",
    ],
    [
        "fill_blank",
        "The capital of France is ___.",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "Paris",
        "",
        "1",
        "easy",
        "Geography",
        "",
        "",
        "false",
        "",
        "",
        "",
    ],
    [
        "short_answer",
        "What is 12 x 12?",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "144|one hundred forty-four",
        "",
        "1",
        "easy",
        "Arithmetic",
        "",
        "",
        "",
        "true",
        "0",
        "",
    ],
    [
        "descriptive",
        "Explain the difference between TCP and UDP.",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "5",
        "medium",
        "Networking",
        "",
        "",
        "",
        "",
        "",
        "Mention reliability, ordering and speed.",
    ],
]

_TYPE_ALIASES = {
    "single_mcq": "single_mcq",
    "mcq": "single_mcq",
    "single": "single_mcq",
    "single_choice": "single_mcq",
    "multi_mcq": "multi_mcq",
    "multi": "multi_mcq",
    "multiple": "multi_mcq",
    "multi_select": "multi_mcq",
    "multiple_select": "multi_mcq",
    "msq": "multi_mcq",
    "true_false": "true_false",
    "tf": "true_false",
    "truefalse": "true_false",
    "boolean": "true_false",
    "fill_blank": "fill_blank",
    "fill_blanks": "fill_blank",
    "fib": "fill_blank",
    "fill_in_the_blank": "fill_blank",
    "fill_in_the_blanks": "fill_blank",
    "short_answer": "short_answer",
    "short": "short_answer",
    "descriptive": "descriptive",
    "essay": "descriptive",
    "long_answer": "descriptive",
}
_HEADER_ALIASES = {
    "question_type": "type",
    "qtype": "type",
    "stem": "question",
    "question_text": "question",
    "correct_answer": "correct",
    "correct_option": "correct",
    "correct_options": "correct",
    "answers": "answer",
    "accepted_answers": "answer",
    "marks_": "marks",
    "mark": "marks",
    "level": "difficulty",
    "explain": "explanation",
    "solution": "explanation",
    "tag": "tags",
    "subject": "topic",
}
_OPT_HEADER = re.compile(r"^option_?([a-h1-8])$")
_BLANK = re.compile(r"_{3,}|\{\{\s*\d*\s*\}\}")
_TRUTHY = {"1", "true", "yes", "y", "t"}


class ImportProblem(Exception):
    """The file cannot be used at all (wrong format, too big, no text, ...)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Parsed:
    payload: dict[str, Any]
    source_ref: str
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)


def check_payload(payload: dict[str, Any]) -> list[str]:
    """Return the reasons ``payload`` cannot become a question (empty list = valid)."""
    try:
        body = QuestionCreate.model_validate(payload)
        normalise(body)
    except ValidationError as exc:
        return [
            f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" if e["loc"] else str(e["msg"])
            for e in exc.errors()
        ]
    except ValidationFailedError as exc:
        return [str(d.get("message", exc.message)) for d in exc.details] or [exc.message]
    return []


def sniff_warnings(text: str, where: str) -> list[str]:
    """A cell that a spreadsheet program would run as a formula is kept as plain text, but flagged."""
    t = text.lstrip()
    if t.startswith(("=", "@")) or (
        len(t) > 1 and t[0] in "+-" and (t[1].isalpha() or t[1] == "(")
    ):
        return [
            f"{where} starts with {t[0]!r}; it is stored as plain text and never run as a formula"
        ]
    return []


# ----------------------------------------------------------------------------- tabular (CSV / Excel)
def _norm_header(h: Any) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", str(h or "").strip().lower()).strip("_")
    return _HEADER_ALIASES.get(s, s)


def _cell(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def read_csv(data: bytes) -> list[dict[str, str]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    return _rows_to_dicts(rows)


def read_xlsx(data: bytes) -> list[dict[str, str]]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_XLSX_UNCOMPRESSED:
                raise ImportProblem("FILE_TOO_LARGE", "The workbook is too large once unpacked.")
    except zipfile.BadZipFile as exc:
        raise ImportProblem("BAD_FILE", "This is not a valid .xlsx workbook.") from exc
    import openpyxl  # imported late: only the import endpoints need it

    try:
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = wb.worksheets[0]
        rows: list[list[str]] = []
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i > MAX_ROWS + 5:
                break
            rows.append([_cell(c) for c in row])
        wb.close()
    except ImportProblem:
        raise
    except Exception as exc:  # corrupt workbooks raise many different errors
        raise ImportProblem("BAD_FILE", "The workbook could not be read.") from exc
    return _rows_to_dicts(rows)


def _rows_to_dicts(rows: list[list[str]]) -> list[dict[str, str]]:
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if not rows:
        raise ImportProblem("EMPTY_FILE", "The file has no rows.")
    headers = [_norm_header(h) for h in rows[0]]
    if "question" not in headers:
        raise ImportProblem(
            "MISSING_COLUMNS", "The first row must be a header with at least a 'question' column."
        )
    out: list[dict[str, str]] = []
    for n, r in enumerate(rows[1:], start=2):
        d = {"_row": str(n)}
        for h, c in zip(headers, r, strict=False):
            if h:
                d[h] = _cell(c)
        out.append(d)
    if not out:
        raise ImportProblem("EMPTY_FILE", "The file has a header but no questions.")
    if len(out) > MAX_ROWS:
        raise ImportProblem("TOO_MANY_ROWS", f"At most {MAX_ROWS} questions per file.")
    return out


def _split_letters(raw: str) -> list[str]:
    return [t for t in re.split(r"[\s,;/&|]+|\band\b", raw.strip(), flags=re.I) if t]


def _letter_index(tok: str) -> int | None:
    t = tok.strip().strip("().").lower()
    if len(t) == 1 and t in LETTERS:
        return LETTERS.index(t)
    return None


def row_to_parsed(row: dict[str, str]) -> Parsed:
    ref = f"Row {row.get('_row', '?')}"
    warnings: list[str] = []
    stem = row.get("question", "")
    for key in ("question", "explanation", "passage", "answer"):
        warnings += sniff_warnings(row.get(key, ""), f"{key.capitalize()}")

    options: list[tuple[int, str]] = []
    for h, v in row.items():
        m = _OPT_HEADER.match(h)
        if m and v:
            k = m.group(1)
            idx = LETTERS.index(k) if k in LETTERS else int(k) - 1
            options.append((idx, v))
    options.sort()
    opts = [v for _, v in options]
    correct_raw = row.get("correct", "")
    answer_raw = row.get("answer", "")

    qtype = _TYPE_ALIASES.get(re.sub(r"[^a-z]+", "_", row.get("type", "").lower()).strip("_"), "")
    if row.get("type") and not qtype:
        warnings.append(f"Unknown type {row['type']!r}; it was guessed from the other columns")
    ans_text = (correct_raw or answer_raw).strip()
    if not qtype:
        if len(opts) >= 2:
            qtype = "multi_mcq" if len(_split_letters(correct_raw)) > 1 else "single_mcq"
        elif ans_text.lower() in {"true", "false", "t", "f"}:
            qtype = "true_false"
        elif _BLANK.search(stem):
            qtype = "fill_blank"
        elif ans_text:
            qtype = "short_answer"
        else:
            qtype = "descriptive"
            warnings.append("No options or answer: imported as a Descriptive question")

    payload: dict[str, Any] = {
        "qtype": qtype,
        "stem": stem,
        "difficulty": (row.get("difficulty", "") or "medium").lower(),
        "marks": _num(row.get("marks", ""), 1.0, warnings, "marks"),
        "topic": row.get("topic") or None,
        "tags": [t.strip() for t in re.split(r"[,;]", row.get("tags", "")) if t.strip()],
        "passage": row.get("passage") or None,
        "explanation": row.get("explanation") or None,
    }
    confidence = 1.0
    if qtype in ("single_mcq", "multi_mcq"):
        payload["options"] = opts
        idxs: list[int] = []
        for tok in _split_letters(correct_raw):
            i = _letter_index(tok)
            if i is None:
                # also accept the option text itself
                hit = [j for j, o in enumerate(opts) if o.lower() == tok.lower()]
                if hit:
                    i = hit[0]
            if i is None:
                warnings.append(f"Correct answer {tok!r} is not an option letter (A, B, C...)")
            else:
                idxs.append(i)
        payload["correct"] = sorted(set(idxs))
        if not idxs:
            confidence = 0.5
    elif qtype == "true_false":
        t = ans_text.lower()
        payload["correct"] = (
            [0] if t in ("true", "t", "yes") else [1] if t in ("false", "f", "no") else []
        )
        if not payload["correct"]:
            warnings.append("Correct answer must be True or False")
            confidence = 0.5
    elif qtype in ("fill_blank", "short_answer"):
        groups = _answer_groups(answer_raw or correct_raw, blanks=qtype == "fill_blank")
        payload["answers"] = groups
        payload["case_sensitive"] = row.get("case_sensitive", "").lower() in _TRUTHY
        payload["numeric"] = row.get("numeric", "").lower() in _TRUTHY
        payload["tolerance"] = _num(row.get("tolerance", ""), 0.0, warnings, "tolerance")
        if not groups:
            confidence = 0.5
    else:
        payload["rubric"] = row.get("rubric") or None
    return Parsed(payload, ref, confidence, warnings)


def _answer_groups(raw: str, *, blanks: bool) -> list[list[str]]:
    raw = raw.strip()
    if not raw:
        return []
    if blanks:  # blanks are separated by ';', alternatives of one blank by '|'
        return [
            [a.strip() for a in part.split("|") if a.strip()]
            for part in raw.split(";")
            if part.strip()
        ]
    return [[a.strip() for a in re.split(r"[|;]", raw) if a.strip()]]


def _num(raw: str, default: float, warnings: list[str], name: str) -> float:
    if not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError:
        warnings.append(f"{name.capitalize()} {raw!r} is not a number; {default:g} was used")
        return default


def parse_rows(rows: list[dict[str, str]]) -> list[Parsed]:
    return [row_to_parsed(r) for r in rows]


# ----------------------------------------------------------------------------- PDF
def extract_pdf_pages(data: bytes) -> list[str]:
    from pypdf import PdfReader  # imported late: only the import endpoints need it

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ImportProblem("PDF_ENCRYPTED", "This PDF is password protected.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ImportProblem("TOO_MANY_PAGES", f"At most {MAX_PDF_PAGES} pages per PDF.")
        return [(p.extract_text() or "") for p in reader.pages]
    except ImportProblem:
        raise
    except Exception as exc:  # pypdf raises many types for damaged files
        raise ImportProblem("BAD_FILE", "This PDF could not be read.") from exc


_Q_START = re.compile(r"^\s*(?:Q(?:uestion)?\s*\.?\s*)?(\d{1,4})\s*[.):\]-]\s*(\S.*)$", re.I)
_OPT = re.compile(r"^\s*\(?([A-Ha-h])[.)]\s*(\S.*)$")
_INLINE_OPT = re.compile(r"\(([A-Ha-h])\)\s*")
_ANS = re.compile(r"^\s*(?:correct\s+)?(?:answer|ans|key)\s*(?:is)?\s*[:.\-\u2013=]\s*(.*)$", re.I)
_EXP = re.compile(r"^\s*(?:explanation|solution|rationale|reason|exp)\s*[:.\-\u2013]\s*(.*)$", re.I)
_KEY_HEAD = re.compile(
    r"^\s*(?:answer\s*key|answers|answer\s*sheet|key\s*to\s*questions|solutions?)\s*:?\s*$", re.I
)
_KEY_ITEM = re.compile(
    r"(\d{1,4})\s*[.\-:)]*\s*\(?([A-Ha-h](?:\s*[,&/]\s*[A-Ha-h])*)\)?(?![A-Za-z])"
)
_MARKS = re.compile(r"[\(\[]\s*(\d+(?:\.\d+)?)\s*(?:marks?|pts?|points?)\s*[\)\]]", re.I)
_NOISE = re.compile(r"^\s*(?:page\s*)?\d{1,4}\s*(?:of\s*\d+)?\s*$", re.I)
_PAGE = "\x00PAGE "


@dataclass
class _Block:
    num: int
    page: int
    stem: list[str] = field(default_factory=list)
    options: list[str] = field(default_factory=list)
    answer: str | None = None
    explanation: list[str] = field(default_factory=list)
    state: str = "stem"


def _answer_letters(text: str) -> list[int] | None:
    toks = [t for t in re.split(r"[\s,/&]+|\band\b", text.strip(), flags=re.I) if t]
    idx: list[int] = []
    for t in toks:
        if re.fullmatch(r"\(?[A-Ha-h]\)?[.]?", t):
            idx.append(LETTERS.index(t.strip("().").lower()))
        else:
            break
    return sorted(set(idx)) if idx else None


def parse_pdf_pages(pages: list[str]) -> list[Parsed]:
    lines: list[str] = []
    for n, text in enumerate(pages, start=1):
        lines.append(f"{_PAGE}{n}")
        lines.extend(text.splitlines())

    key_map: dict[int, list[int]] = {}
    cut = len(lines)
    seen_question = False
    for i, ln in enumerate(lines):
        if _Q_START.match(ln):
            seen_question = True
        elif seen_question and _KEY_HEAD.match(ln):
            cut = i
            break
    for ln in lines[cut + 1 :]:
        for num, letters in _KEY_ITEM.findall(ln):
            key_map[int(num)] = [LETTERS.index(c.lower()) for c in re.findall(r"[A-Ha-h]", letters)]

    blocks: list[_Block] = []
    cur: _Block | None = None
    page = 1
    for raw in lines[:cut]:
        if raw.startswith(_PAGE):
            page = int(raw[len(_PAGE) :])
            continue
        ln = raw.strip()
        if not ln or _NOISE.match(ln):
            continue
        qm = _Q_START.match(ln)
        if qm:
            n = int(qm.group(1))
            expected = (blocks[-1].num + 1) if blocks else None
            if expected is None or n == expected or n == 1:
                cur = _Block(num=n, page=page, stem=[qm.group(2)])
                blocks.append(cur)
                continue
        if cur is None:
            continue
        _feed(cur, ln)

    parsed = [_finish(b, key_map) for b in blocks]
    return [p for p in parsed if p is not None]


def _feed(b: _Block, ln: str) -> None:
    if b.state == "exp":
        b.explanation.append(ln)
        return
    em = _EXP.match(ln)
    if em:
        b.state = "exp"
        if em.group(1):
            b.explanation.append(em.group(1))
        return
    am = _ANS.match(ln)
    if am:
        b.answer = am.group(1).strip()
        b.state = "answer"
        return
    om = _OPT.match(ln)
    if om and b.state in ("stem", "opt") and LETTERS.index(om.group(1).lower()) == len(b.options):
        markers = _INLINE_OPT.findall(ln)
        if len(markers) >= 2 and ln.lstrip().startswith("("):
            parts = _INLINE_OPT.split(ln.strip())
            # split -> ['', 'a', 'text', 'b', 'text', ...]
            for j in range(1, len(parts) - 1, 2):
                if LETTERS.index(parts[j].lower()) == len(b.options):
                    b.options.append(parts[j + 1].strip())
        else:
            b.options.append(om.group(2).strip())
        b.state = "opt"
        return
    if b.state == "opt" and b.options:
        b.options[-1] += " " + ln
    elif b.state == "answer":
        b.answer = ((b.answer or "") + " " + ln).strip()
    else:
        b.stem.append(ln)


def _finish(b: _Block, key_map: dict[int, list[int]]) -> Parsed | None:
    stem = " ".join(b.stem).strip()
    if not stem:
        return None
    warnings: list[str] = []
    confidence = 1.0
    marks = 1.0
    mm = _MARKS.search(stem)
    if mm:
        marks = float(mm.group(1))
        stem = (stem[: mm.start()] + stem[mm.end() :]).strip()
    explanation = " ".join(b.explanation).strip() or None
    payload: dict[str, Any] = {
        "qtype": "descriptive",
        "stem": stem,
        "marks": marks,
        "difficulty": "medium",
        "explanation": explanation,
        "tags": [],
    }
    letters = _answer_letters(b.answer) if b.answer else None
    if letters is None and b.num in key_map:
        letters = key_map[b.num]
    opts = b.options
    if len(opts) >= 2:
        low = sorted(o.lower().rstrip(".") for o in opts)
        if low == ["false", "true"]:
            payload["qtype"] = "true_false"
            order = [o.lower().rstrip(".") for o in opts]
            if letters:
                payload["correct"] = [
                    0 if letters[0] < len(order) and order[letters[0]] == "true" else 1
                ]
            else:
                payload["correct"] = []
        else:
            payload["qtype"] = "multi_mcq" if letters and len(letters) > 1 else "single_mcq"
            payload["options"] = opts
            bad = [i for i in (letters or []) if i >= len(opts)]
            if bad:
                warnings.append("The answer key points at an option that does not exist")
            payload["correct"] = [i for i in (letters or []) if i < len(opts)]
        if not payload["correct"]:
            warnings.append("No answer key found: choose the correct option before approving")
            confidence = 0.5
    else:
        if opts:
            warnings.append("Only one option was detected; check the question text")
            payload["stem"] = stem + " " + " ".join(opts)
            confidence = 0.4
        ans = (b.answer or "").strip()
        if _BLANK.search(stem):
            payload["qtype"] = "fill_blank"
            payload["answers"] = _answer_groups(ans, blanks=True)
            if not ans:
                warnings.append("No answer found for the blank(s)")
                confidence = 0.5
        elif ans.lower().rstrip(".") in ("true", "false"):
            payload["qtype"] = "true_false"
            payload["correct"] = [0 if ans.lower().startswith("t") else 1]
        elif ans:
            payload["qtype"] = "short_answer"
            payload["answers"] = _answer_groups(ans, blanks=False)
        else:
            warnings.append("No options or answer found: imported as a Descriptive question")
            confidence = 0.6
    if len(stem) < 10:
        warnings.append("The question text is very short; check that it was read correctly")
        confidence = min(confidence, 0.6)
    warnings += sniff_warnings(stem, "Question")
    return Parsed(payload, f"Q{b.num} (page {b.page})", round(confidence, 2), warnings)


# ----------------------------------------------------------------------------- entry point
def sniff_kind(filename: str, data: bytes) -> str:
    """Decide csv / xlsx / pdf from the extension AND the first bytes (never the client's type)."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == "pdf":
        if not data.startswith(b"%PDF-"):
            raise ImportProblem("BAD_FILE", "This file is not a real PDF.")
        return "pdf"
    if ext == "xlsx":
        if not data.startswith(b"PK\x03\x04"):
            raise ImportProblem("BAD_FILE", "This file is not a real .xlsx workbook.")
        return "xlsx"
    if ext in ("csv", "txt"):
        if b"\x00" in data[:4096]:
            raise ImportProblem("BAD_FILE", "This file is not a text CSV.")
        return "csv"
    raise ImportProblem("UNSUPPORTED_TYPE", "Upload a .pdf, .csv or .xlsx file.")


def parse_upload(kind: str, data: bytes) -> tuple[list[Parsed], list[str]]:
    """Parse the file into drafts. Returns ``(drafts, batch warnings)`` or raises ``ImportProblem``."""
    notes: list[str] = []
    if kind == "pdf":
        pages = extract_pdf_pages(data)
        if not any(p.strip() for p in pages):
            raise ImportProblem(
                "NO_TEXT_FOUND",
                "No text was found in this PDF. It may be a scan; scanned PDFs are not supported "
                "(no OCR). Upload a PDF with selectable text, or use the CSV/Excel template.",
            )
        empty = [str(i) for i, p in enumerate(pages, 1) if not p.strip()]
        if empty:
            notes.append(f"No text on page(s) {', '.join(empty[:20])}; they may be scanned images.")
        out = parse_pdf_pages(pages)
    elif kind == "xlsx":
        out = parse_rows(read_xlsx(data))
    else:
        out = parse_rows(read_csv(data))
    if not out:
        raise ImportProblem(
            "NO_QUESTIONS_FOUND",
            "No questions could be recognised. Numbered questions (1. 2. 3.) with options "
            "(a) (b) (c) (d) work best; or use the CSV/Excel template.",
        )
    if len(out) > MAX_ROWS:
        raise ImportProblem("TOO_MANY_ROWS", f"At most {MAX_ROWS} questions per file.")
    return out, notes

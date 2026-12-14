"""Privacy policy for text copied out of a Moodle backup (policy version ``2026-12-privacy-1``).

What the converter does about personal data, in one place:

* **Refuses** backups that contain user records (see ``moodle._gate``): users, enrolments, role
  assignments, grades, logs, comments, completion, group members, issued badges, user files.
* **Redacts** e-mail addresses written as plain text in course content, because a teacher's or learner's
  address is personal data and must not travel into a learner-facing package. ``mailto:`` links are
  removed by the HTML converter (the link text stays).
* **Keeps** addresses on reserved documentation domains (``example.com``, ``*.invalid``, ``*.test`` ...):
  they cannot belong to a person and are common in legitimate teaching material (form validation,
  e-mail exercises).
* **Keeps** addresses inside code (fenced blocks and inline code spans): programming lessons routinely
  contain ``user@host`` examples and rewriting code would corrupt it. They are counted and reported
  (``emailsKeptInCode``) so a reviewer can look.
* **Never copies** author names (counted only), the backup's file name (replaced by a hash label) or the
  addresses themselves into the report: only counts are reported.

* **Flags, never deletes,** likely phone numbers and common personal identifiers (see ``scan_identifiers``):
  each is a finding with a stable id (``P001`` ...) that a human must resolve in the review record before
  the package can be approved for the shared catalogue.

APPROVED BY THE OWNER (Dec 2026): redaction by default, documentation domains and code kept,
``--email-policy keep`` as an explicit, recorded operator opt-out, and detect-and-flag for phone numbers and
identifiers. Still OPEN: whether addresses inside code should also be redacted (kept today, reported).
"""

import re
from dataclasses import dataclass

POLICY_VERSION = "2026-12-privacy-1"
REDACTION = "[email removed]"
POLICIES = ("redact", "keep")

# local part: the Markdown escaper writes "_" as "\_", so an escaped underscore belongs to the address
_EMAIL = re.compile(
    r"(?<![\w.+%\\-])(?:[A-Za-z0-9.%+-]|\\_){1,64}@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}(?![\w-])"
)
_FENCE = re.compile(r"(?ms)^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]{0,3}\1[`~]*[ \t]*$|\Z)")
_INLINE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)
_DOC_DOMAINS = frozenset({"example.com", "example.net", "example.org", "example.edu"})
_DOC_SUFFIXES = (".example", ".invalid", ".test", ".localhost")


@dataclass
class EmailScan:
    text: str
    redacted: int = 0
    kept_documentation: int = 0
    kept_in_code: int = 0
    kept_by_policy: int = 0


def is_documentation_domain(domain: str) -> bool:
    domain = domain.lower().rstrip(".")
    return domain in _DOC_DOMAINS or any(domain == s[1:] or domain.endswith(s) for s in _DOC_SUFFIXES) or any(
        domain.endswith("." + d) for d in _DOC_DOMAINS
    )


def _code_spans(markdown: str) -> list[tuple[int, int]]:
    spans = [m.span() for m in _FENCE.finditer(markdown)]
    for m in _INLINE.finditer(markdown):
        if not any(a <= m.start() < b for a, b in spans):
            spans.append(m.span())
    return sorted(spans)


def scan_emails(markdown: str, policy: str = "redact") -> EmailScan:
    """Apply the e-mail policy to Markdown text. Counts only; nothing personal is returned."""
    if "@" not in markdown:
        return EmailScan(markdown)
    result = EmailScan(markdown)
    spans = _code_spans(markdown)
    out: list[str] = []
    position = 0

    def handle(chunk: str) -> str:
        def sub(match: re.Match[str]) -> str:
            address = match.group(0).replace("\\_", "_")
            domain = address.rsplit("@", 1)[1]
            if is_documentation_domain(domain):
                result.kept_documentation += 1
                return match.group(0)
            if policy == "redact":
                result.redacted += 1
                return REDACTION
            result.kept_by_policy += 1  # --email-policy keep: kept on request, still counted and reported
            return match.group(0)

        return _EMAIL.sub(sub, chunk)

    for start, end in spans:
        out.append(handle(markdown[position:start]))
        code = markdown[start:end]
        result.kept_in_code += len(_EMAIL.findall(code))
        out.append(code)
        position = end
    out.append(handle(markdown[position:]))
    result.text = "".join(out)
    return result


# ----------------------------------------------------------------------------------------------------------
# Likely personal identifiers other than e-mail (policy ``2026-12-privacy-1``, approved Dec 2026).
#
# DETECT AND FLAG ONLY. Nothing is removed or rewritten: a match is a *possible* personal identifier that a
# human must resolve in the review record (``accepted`` with a note, or ``false_positive``). Matches are
# counted and located (item and kind), never copied: the value itself never enters a report or a review file.
# The patterns are deliberately simple and will both miss real identifiers (other countries' formats,
# spaced or obfuscated digits, names, addresses, text inside images and files) and flag harmless text
# (fictional numbers in examples, version strings, large quantities). Detection never proves the absence of
# personal data.

IDENTIFIER_KINDS = ("phone", "national_id", "payment_card", "labelled_id")

_PHONE = re.compile(
    r"(?<![\w.+-])(?:"
    r"\+\d{1,3}[\s.-]?\(?\d{1,4}\)?(?:[\s.-]?\d{2,4}){2,4}"  # international: +91 98765 43210, +44 20 7946 0958
    r"|\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}"  # North American: (555) 123-4567, 555-123-4567
    r"|0\d{2,4}[\s-]\d{6,8}"  # trunk-prefixed: 044-12345678, 020 79460958
    r"|[6-9]\d{4}[\s-]?\d{5}"  # Indian mobile: 98765 43210, 9876543210
    r")(?![\w-])"
)
_AADHAAR = re.compile(r"(?<![\w-])(?<!\d[\s-])\d{4}[\s-]\d{4}[\s-]\d{4}(?![\w-]|[\s-]\d)")  # neither the head nor the tail of a longer number
_SSN = re.compile(r"(?<![\w-])(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\w-])")
_PAN = re.compile(r"(?<![\w-])[A-Z]{5}\d{4}[A-Z](?![\w-])")
_CARD = re.compile(r"(?<![\w-])(?:\d[ -]?){12,18}\d(?![\w-])")
_LABELLED = re.compile(
    r"\b(?:roll|reg(?:istration)?|enrol(?:l?ment)?|student|employee|staff|admission)\b[\s_-]*"
    r"(?:no\.?|number|num|id|#)[\s:=#-]*[A-Z0-9][A-Z0-9/-]{3,19}\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class IdentifierFinding:
    kind: str  # one of IDENTIFIER_KINDS
    in_code: bool  # inside a code fence or inline code span (usually an example, still flagged)


def _luhn(digits: str) -> bool:
    total, alt = 0, False
    for char in reversed(digits):
        n = int(char)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
        alt = not alt
    return total % 10 == 0


def scan_identifiers(markdown: str) -> list[IdentifierFinding]:
    """Possible phone numbers and common personal identifiers in Markdown text, in document order.
    The text is never changed and the matched values are never returned."""
    if not markdown or not any(ch.isdigit() for ch in markdown):
        return []
    spans = _code_spans(markdown)
    hits: list[tuple[int, str]] = []
    claimed: list[tuple[int, int]] = []

    def take(pattern: re.Pattern[str], kind: str, check: object = None) -> None:
        for m in pattern.finditer(markdown):
            if any(a < m.end() and m.start() < b for a, b in claimed):
                continue  # one identifier is reported once, under the most specific kind
            if callable(check) and not check(m.group(0)):
                continue
            claimed.append(m.span())
            hits.append((m.start(), kind))

    take(_PAN, "national_id")
    take(_SSN, "national_id")
    take(_CARD, "payment_card", lambda s: 13 <= len(re.sub(r"\D", "", s)) <= 19 and _luhn(re.sub(r"\D", "", s)))
    take(_AADHAAR, "national_id")
    take(_LABELLED, "labelled_id")
    take(_PHONE, "phone", lambda s: 9 <= len(re.sub(r"\D", "", s)) <= 15)
    hits.sort()
    return [IdentifierFinding(kind, any(a <= pos < b for a, b in spans)) for pos, kind in hits]

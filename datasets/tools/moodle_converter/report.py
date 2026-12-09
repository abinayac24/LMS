"""Stage 7: conversion report: ``conversion-report.json`` (machine) and ``conversion-report.md`` (people).

The report lives next to the package, never inside it, and is the only output with a wall-clock
timestamp. It contains no personal data: file author names are counted, not listed; mail addresses
in content are never copied; backups with user data are refused before anything is read.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import NAME, VERSION
from .cim import CimCourse

REPORT_FORMAT = "agnohire-moodle-conversion-report"
REPORT_VERSION = "1.0"


def base_report(source: dict[str, Any], options: dict[str, Any]) -> dict[str, Any]:
    return {
        "reportFormat": REPORT_FORMAT,
        "reportVersion": REPORT_VERSION,
        "status": "started",
        "generatedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "converter": {"name": NAME, "version": VERSION},
        "options": options,
        "source": source,
        "review": {
            "required": True,
            "status": "pending",
            "note": "A person must review this report and the package before it is promoted into datasets/. "
            "The converter never publishes anything.",
        },
    }


def add_conversion(report: dict[str, Any], course: CimCourse, emitted: Any | None) -> None:
    by_type: dict[str, dict[str, int]] = {}
    items = []
    for record in course.records:
        counts = by_type.setdefault(record.source_type, {"discovered": 0, "converted": 0, "partial": 0, "unsupported": 0})
        counts["discovered"] += 1
        counts[record.status] += 1
        keys = [lesson.key for lesson in record.lessons if lesson.key]
        item = {
            "sourceId": record.source_ref, "sourceType": record.source_type, "title": record.title,
            "sourceSection": record.source_section, "status": record.status, "outputLessons": keys,
            "notes": record.notes,
        }
        if record.loss_count:
            item["lossCount"] = record.loss_count
            item["losses"] = record.losses
        items.append(item)
    severities: dict[str, int] = {}
    reasons: dict[str, int] = {}
    for item in course.unsupported:
        severities[item.severity] = severities.get(item.severity, 0) + 1
        reasons[item.reason] = reasons.get(item.reason, 0) + 1
    report["course"] = {"title": course.title, "code": course.code}
    report["counts"] = {
        "itemsDiscovered": len(course.records),
        "byType": dict(sorted(by_type.items())),
        "unsupportedEntries": len(course.unsupported),
        "unsupportedBySeverity": dict(sorted(severities.items())),
        "unsupportedByReason": dict(sorted(reasons.items())),
        "warnings": len(course.warnings),
        "output": dict(emitted.counts) if emitted is not None else None,
    }
    report["items"] = items
    statuses = [r.status for r in course.records]
    complete = bool(statuses) and all(s == "converted" for s in statuses) and not course.structure_issues
    report["completeness"] = {
        "complete": complete,
        "converted": statuses.count("converted"),
        "partial": statuses.count("partial"),
        "unsupported": statuses.count("unsupported"),
        "structureIssues": course.structure_issues,
        "statement": ("Every discovered item was converted completely." if complete else
                      "NOT complete: some items are partial or unsupported, or the backup is structurally incomplete. "
                      "Review the partial and unsupported lists before using this package."),
    }
    report["privacy"] = course.privacy
    report["unsupported"] = [{"id": f"U{n:03d}", **u.as_dict()} for n, u in enumerate(course.unsupported, 1)]
    report["warnings"] = course.warnings
    report["files"] = course.file_stats
    report["rights"] = {
        "supplied": course.rights is not None and bool(course.rights.as_dict()),
        "values": course.rights.as_dict() if course.rights is not None else None,
        "note": "Rights are recorded only as supplied by the operator; the converter never fills them in.",
    }
    if emitted is not None:
        report["mapping"] = {
            "modules": emitted.module_keys,
            "lessons": emitted.lesson_keys,
            "files": [{"path": f["path"], "source": f.get("source"), "sha256": f["sha256"]} for f in emitted.files if "source" in f],
        }


def write(report: dict[str, Any], out_dir: Path) -> None:
    (out_dir / "conversion-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "conversion-report.md").write_text(markdown(report), encoding="utf-8")


def _cell(value: Any) -> str:
    return str(value if value is not None else "").replace("|", "\\|").replace("\n", " ")


def markdown(report: dict[str, Any]) -> str:
    lines = [f"# Moodle conversion report: {report.get('status', '?').upper()}", ""]
    source = report.get("source") or {}
    output = report.get("output") or {}
    lines += [
        f"- Converter: {report['converter']['name']} {report['converter']['version']}",
        f"- Generated: {report.get('generatedAt')}",
        f"- Source backup: `{_cell(source.get('label'))}` (file name withheld) SHA-256 `{_cell(source.get('sha256'))}`",
        f"- Moodle release: {_cell(source.get('moodleRelease'))}",
    ]
    if report.get("error"):
        error = report["error"]
        lines += ["", "## Failed", "", f"**{_cell(error.get('code'))}**: {_cell(error.get('message'))}", "",
                  "No package was produced; nothing was published."]
        return "\n".join(lines) + "\n"
    completeness = report.get("completeness")
    if completeness:
        lines += ["", f"> **{'COMPLETE' if completeness['complete'] else 'INCOMPLETE'}**: {_cell(completeness['statement'])} "
                  f"(converted {completeness['converted']}, partial {completeness['partial']}, unsupported {completeness['unsupported']})"]
        for issue in completeness.get("structureIssues") or []:
            lines.append(f"> - **{_cell(issue['severity']).upper()} {_cell(issue['code'])}**: {_cell(issue['detail'])}")
    privacy = report.get("privacy")
    if privacy:
        lines += ["", f"- Privacy policy {_cell(privacy.get('policyVersion'))}: e-mails redacted {privacy.get('emailsRedacted')}, "
                  f"kept (documentation domains) {privacy.get('emailsKeptDocumentationDomain')}, kept in code {privacy.get('emailsKeptInCode')}, "
                  f"kept by operator policy {privacy.get('emailsKeptByPolicy')}; possible phone numbers or identifiers flagged for human review {privacy.get('identifiersFlagged', 0)}"]
    if report.get("refusal"):
        refusal = report["refusal"]
        lines += ["", "## Refused", "", f"**{refusal['code']}**: {_cell(refusal['message'])}"
                  + (f" ({_cell(refusal.get('where'))})" if refusal.get("where") else ""), "",
                  "No package was produced."]
        return "\n".join(lines) + "\n"
    if report.get("course"):
        lines.append(f"- Course: {_cell(report['course']['title'])} ({_cell(report['course']['code'])})")
    if output:
        lines += [
            f"- Package version: {_cell(output.get('packageVersion'))}, content version: {_cell(output.get('contentVersion'))}, format {_cell(output.get('formatVersion'))}",
            f"- ZIP: `{_cell(output.get('zipFile'))}` SHA-256 `{_cell(output.get('zipSha256'))}`",
            f"- Content SHA-256: `{_cell(output.get('contentSha256'))}`",
        ]
    counts = report.get("counts") or {}
    if counts.get("output"):
        out = counts["output"]
        lines += ["", "## Output", "", "| Modules | Sections | Lessons | File resources | Link resources |", "|---|---|---|---|---|",
                  f"| {out['modules']} | {out['sections']} | {out['lessons']} | {out['fileResources']} | {out['linkResources']} |"]
    if counts.get("byType"):
        lines += ["", "## Discovered items", "", "| Type | Discovered | Converted | Partial | Unsupported |", "|---|---|---|---|---|"]
        for kind, c in counts["byType"].items():
            lines.append(f"| {_cell(kind)} | {c['discovered']} | {c['converted']} | {c['partial']} | {c['unsupported']} |")
    partial = [i for i in report.get("items") or [] if i["status"] == "partial"]
    if partial:
        lines += ["", f"## Partially converted ({len(partial)}): some of the source did not reach the package", ""]
        for item in partial:
            what = "; ".join(item.get("losses") or item.get("notes") or [])
            lines.append(f"- `{_cell(item['sourceId'])}` {_cell(item['title'])}: {_cell(what)}")
    unsupported = report.get("unsupported") or []
    lines += ["", f"## Not converted ({len(unsupported)}): a review decision is needed for each", ""]
    if unsupported:
        lines += ["| Severity | Type | Id | Title | Section | Reason | Recommended action |", "|---|---|---|---|---|---|---|"]
        for u in unsupported:
            lines.append(
                f"| {_cell(u['severity'])} | {_cell(u['activityType'])} | {_cell(u['activityId'])} | {_cell(u['title'])} | "
                f"{_cell(u['sourceSection'])} | {_cell(u['reason'])}{(': ' + _cell(u['detail'])) if u.get('detail') else ''} | {_cell(u['recommendedAction'])} |"
            )
    else:
        lines.append("Nothing.")
    warnings = report.get("warnings") or []
    lines += ["", f"## Warnings ({len(warnings)})", ""]
    lines += [f"- `{_cell(w['code'])}` {_cell(w['detail'])} ({_cell(w['where'])})" for w in warnings] or ["None."]
    validation = report.get("validation") or {}
    if validation:
        lines += ["", "## Validation", "", f"- Self-check: {_cell(validation.get('selfCheck'))}"]
        lines += [f"  - {_cell(p)}" for p in validation.get("problems", [])]
        lines.append(f"- Importer validation: {_cell(validation.get('importerValidation'))}")
    integrity = (report.get("integrity") or {}).get("checks") or []
    if integrity:
        lines += ["", "## Integrity", ""]
        lines += [f"- {'PASS' if c['ok'] else 'FAIL'} {_cell(c['name'])}{(' (' + _cell(c['detail']) + ')') if c.get('detail') else ''}" for c in integrity]
    rights = report.get("rights") or {}
    lines += ["", "## Rights and review", "",
              f"- Rights supplied by the operator: {'yes' if rights.get('supplied') else 'NO (must be supplied before publication)'}",
              "- Review: REQUIRED, status pending. Do not place this package in datasets/ without an approved review."]
    return "\n".join(lines) + "\n"

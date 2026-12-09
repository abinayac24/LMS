"""Command line: one conversion, end to end, offline.

    python datasets/tools/moodle_convert.py BACKUP.mbz --out OUT_DIR --key KEY
        [--code CODE] [--version 1.0] [--content-version 1] [--provenance rights.json]
        [--email-policy redact|keep]

Output (OUT_DIR must not exist or be empty; nothing is ever overwritten):

    OUT_DIR/package/                      manifest.json, lessons/, files/        (only after every check passed)
    OUT_DIR/build/<key>-agnohire-course-package-v<version>.zip (+ .zip.sha256)   (only after every check passed)
    OUT_DIR/conversion-report.json / .md                                         (always, when it can be written)

Everything is built in a private staging folder and published into OUT_DIR only after the self-check, the
ZIP integrity verification and the activity accounting all pass; the published copy is then verified once
more and removed again if that fails. A failed run therefore leaves a report and nothing that looks like a
package.

Exit codes:
    0  converted: a verified package was published. The report says whether it is COMPLETE or has partial /
       unsupported items; exit 0 does NOT mean "everything converted" (see completeness in the report)
    1  usage error (bad arguments, unusable output folder); nothing was written
    2  refused: the backup is unsafe or unusable (corrupt, hostile, contains user data, ...)
    3  failed validation: a package was built but did not pass its own checks; nothing was published
    4  internal error: an unexpected exception; nothing was published
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import VERSION
from .archive import extract
from .cim import Rights
from .convert import Options, convert
from .emit import EXTENSION_KEY, FORMAT_VERSION, EmitOptions, emit
from .errors import ConversionRefused
from .governance import TEMPLATE_NAME, build_review_template
from .limits import Limits
from .moodle import read_backup
from .netguard import no_network
from .pack import build_zip, verify
from .privacy import POLICIES
from .report import add_conversion, base_report, write
from .selfcheck import check_package, forbidden_keys

EXIT_OK, EXIT_USAGE, EXIT_REFUSED, EXIT_INVALID, EXIT_ERROR = 0, 1, 2, 3, 4

_KEY = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
_CODE = re.compile(r"^[A-Z0-9][A-Z0-9-]{0,49}$")
_VERSION = re.compile(r"^\d{1,3}\.\d{1,3}$")
_RIGHTS_FIELDS = ("licence", "licenceUrl", "rightsHolder", "attribution", "grantReference", "grantScope")
_GRANT_SCOPES = ("all-institutions", "named-institutions", "internal-only")


class UsageError(Exception):
    pass


def load_rights(path: Path | None) -> Rights | None:
    if path is None:
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise UsageError(f"--provenance: cannot read JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise UsageError("--provenance must be a JSON object")
    unknown = sorted(set(data) - set(_RIGHTS_FIELDS))
    if unknown:
        raise UsageError(f"--provenance: unknown field(s) {unknown}; allowed: {list(_RIGHTS_FIELDS)}")
    if forbidden_keys(data):
        raise UsageError("--provenance uses a field name the importer refuses")
    for key, value in data.items():
        if value is not None and (not isinstance(value, str) or len(value) > 500 or not value.strip()):
            raise UsageError(f"--provenance: {key} must be a non-empty string of at most 500 characters")
    if data.get("licenceUrl") and not str(data["licenceUrl"]).startswith("https://"):
        raise UsageError("--provenance: licenceUrl must be https://")
    if data.get("grantScope") and data["grantScope"] not in _GRANT_SCOPES:
        raise UsageError(f"--provenance: grantScope must be one of {list(_GRANT_SCOPES)}")
    return Rights(**{k: (v.strip() if isinstance(v, str) else None) for k, v in data.items()})


def _inside_catalogue(out_dir: Path) -> bool:
    """True when ``out_dir`` is inside the repository's datasets/ tree (the catalogue's source)."""
    for parent in [out_dir, *out_dir.parents]:
        if (parent / "PACKAGE_STANDARD.md").is_file():
            return True
    return False


def _publish(stage: Path, out_dir: Path, created: list[Path]) -> None:
    """Copy the verified staging artefacts into ``out_dir``. Every target must not exist (nothing is
    overwritten); each is recorded in ``created`` BEFORE it is copied so a partial copy can be removed."""
    names = ("package", "build")
    for name in names:
        if (out_dir / name).exists():
            raise FileExistsError(f"{out_dir / name} already exists and is never overwritten")
    for name in names:
        target = out_dir / name
        created.append(target)
        shutil.copytree(stage / name, target)


def _unpublish(created: list[Path]) -> None:
    """Remove only what this run created (the output folder was empty or new when the run started)."""
    for path in created:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)
    created.clear()


def _write_report(report: dict[str, Any], out_dir: Path) -> None:
    try:
        write(report, out_dir)
    except OSError as exc:  # never let a report problem hide the real outcome
        print(f"warning: the report could not be written ({type(exc).__name__})", file=sys.stderr)


def run(backup: Path, out_dir: Path, key: str, code: str | None, version: str, content_version: int,
        provenance: Path | None, limits: Limits | None = None, email_policy: str = "redact") -> tuple[int, dict[str, Any]]:
    limits = limits or Limits()
    if not _KEY.match(key):
        raise UsageError("--key must be lowercase letters, digits and hyphens (2-63 characters)")
    if code is not None and not _CODE.match(code):
        raise UsageError("--code must be A-Z, 0-9 and hyphens (1-50 characters, starting with a letter or digit)")
    if not _VERSION.match(version):
        raise UsageError("--version must look like 1.0")
    if content_version < 1:
        raise UsageError("--content-version must be 1 or greater")
    if email_policy not in POLICIES:
        raise UsageError(f"--email-policy must be one of {list(POLICIES)}")
    out_dir = out_dir.resolve()
    if out_dir.exists() and (not out_dir.is_dir() or any(out_dir.iterdir())):
        raise UsageError(f"{out_dir} must not exist or must be an empty folder (nothing is overwritten)")
    if _inside_catalogue(out_dir):
        raise UsageError("Write the output outside datasets/: promotion into the catalogue is a separate, reviewed step")
    rights = load_rights(provenance)
    if not backup.is_file():
        raise UsageError(f"{backup} does not exist")

    source_sha = hashlib.sha256()
    with backup.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            source_sha.update(chunk)
    digest_hex = source_sha.hexdigest()
    # The original file name is NOT recorded anywhere (it can carry site, course or person names): the
    # backup is identified by its content hash and a label derived from it.
    label = f"backup-{digest_hex[:12]}"
    source = {"label": label, "sha256": digest_hex, "sizeBytes": backup.stat().st_size}
    options = {"key": key, "code": code, "version": version, "contentVersion": content_version,
               "provenanceSupplied": rights is not None, "emailPolicy": email_policy}
    report = base_report(source, options)
    report["published"] = False
    out_dir.mkdir(parents=True, exist_ok=True)

    created: list[Path] = []
    stage = Path(tempfile.mkdtemp(prefix="mbz-stage-"))
    try:
        with no_network():
            extracted = extract(backup, stage / "work", limits)
            source["archiveFormat"] = extracted.archive_format
            source["archiveEntries"] = extracted.entry_count
            source["expandedBytes"] = extracted.total_bytes
            backup_model = read_backup(extracted, limits)
            course = convert(backup_model, Options(code=code, rights=rights, email_policy=email_policy), limits)
            source.update({k: v for k, v in course.source.items()})
            backup_date = course.source.get("backupDate")
            backup_iso = (
                datetime.fromtimestamp(int(backup_date), timezone.utc).isoformat().replace("+00:00", "Z")
                if isinstance(backup_date, int) and backup_date > 0 else None
            )
            emitted = emit(course, stage / "package", EmitOptions(
                package_version=version, content_version=content_version,
                source={
                    "type": "moodle_mbz", "id": f"mbz-sha256:{digest_hex}", "reference": label,
                    "sourceVersion": course.source.get("moodleRelease"), "backupDate": backup_iso,
                    "courseShortname": course.source.get("courseShortname"),
                },
            ), limits)
            add_conversion(report, course, emitted)
            problems = check_package(emitted.manifest, emitted.manifest_bytes, stage / "package", limits)
            report["validation"] = {
                "selfCheck": "passed" if not problems else "failed",
                "problems": problems[:200],
                "importerValidation": "not run by the converter: the authoritative check is the LMS-AH import validation "
                                      "(run it before promotion, see README)",
            }
            zip_name = f"{key}-agnohire-course-package-v{version}.zip"
            report["output"] = {
                "formatVersion": FORMAT_VERSION, "packageVersion": version, "contentVersion": content_version,
                "contentSha256": emitted.content_sha256,
                "manifestSha256": hashlib.sha256(emitted.manifest_bytes).hexdigest(),
            }
            if problems:
                report["status"] = "failed_validation"
                report["failure"] = "The package failed its self-check; nothing was published."
                _write_report(report, out_dir)
                return EXIT_INVALID, report
            staged_zip = stage / "build" / zip_name
            digest = build_zip(stage / "package", staged_zip)
            checks = verify(staged_zip, stage / "package", emitted.files, emitted.manifest_bytes, limits.package_max_zip_bytes)
            accounted = len(course.records) == len({r.source_ref for r in course.records})
            listed = {f"{a.modulename}:{a.moduleid}" for a in backup_model.info.content_activities}
            recorded = {r.source_ref for r in course.records}
            checks.append({"name": "every activity listed in the backup appears in the report exactly once",
                           "ok": accounted and listed <= recorded, "detail": f"{len(listed)} activities"})
            report["integrity"] = {"checks": checks}
            if not all(c["ok"] for c in checks):
                report["status"] = "failed_validation"
                report["failure"] = "Integrity verification failed; the ZIP was discarded and nothing was published."
                _write_report(report, out_dir)
                return EXIT_INVALID, report

            # every check passed in staging: publish, then verify the published copy once more
            try:
                _publish(stage, out_dir, created)
                final = verify(out_dir / "build" / zip_name, out_dir / "package", emitted.files,
                               emitted.manifest_bytes, limits.package_max_zip_bytes)
                checks.append({"name": "published copy passes the same integrity checks again",
                               "ok": all(c["ok"] for c in final), "detail": f"{sum(1 for c in final if not c['ok'])} failing"})
                if not checks[-1]["ok"]:
                    raise _PublishedCopyInvalid
                # governance handoff: an UNAPPROVED review record bound to this exact ZIP (the converter never approves)
                template_path = out_dir / TEMPLATE_NAME
                created.append(template_path)
                template = build_review_template(course, digest, emitted.manifest["extensions"][EXTENSION_KEY], label)
                template_path.write_text(json.dumps(template, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            except _PublishedCopyInvalid:
                _unpublish(created)
                report["status"] = "failed_validation"
                report["failure"] = "The published copy failed verification and was removed."
                _write_report(report, out_dir)
                return EXIT_INVALID, report
            except BaseException:
                _unpublish(created)
                raise
            report["output"].update({"packageDir": "package/", "zipFile": f"build/{zip_name}", "zipSha256": digest,
                                     "reviewTemplate": TEMPLATE_NAME, "governanceStatus": "pending: not reviewed, not approved"})
            report["published"] = True
            report["status"] = "converted"
            _write_report(report, out_dir)
            return EXIT_OK, report
    except ConversionRefused as refusal:
        _unpublish(created)
        report["status"] = "refused"
        report["refusal"] = refusal.as_dict()
        _write_report(report, out_dir)
        return EXIT_REFUSED, report
    except Exception as exc:  # noqa: BLE001 - last line of defence: a report and a clean folder, never a half package
        _unpublish(created)
        if os.environ.get("MOODLE_CONVERT_DEBUG"):
            traceback.print_exc()
        report["status"] = "error"
        report["published"] = False
        report.pop("output", None)
        report["error"] = {"code": "INTERNAL_ERROR", "exception": type(exc).__name__,
                           "message": "An unexpected error stopped the conversion; nothing was published. "
                                      "Re-run with MOODLE_CONVERT_DEBUG=1 for the traceback."}
        _write_report(report, out_dir)
        return EXIT_ERROR, report
    finally:
        shutil.rmtree(stage, ignore_errors=True)


class _PublishedCopyInvalid(Exception):
    pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="moodle_convert", description=f"Offline Moodle .mbz converter {VERSION}")
    parser.add_argument("backup", type=Path, help="synthetic or authorised Moodle course backup (.mbz)")
    parser.add_argument("--out", type=Path, required=True, help="new, empty output folder outside datasets/")
    parser.add_argument("--key", required=True, help="dataset key, e.g. synthetic-systems-101")
    parser.add_argument("--code", help="course code (default: derived from the Moodle short name)")
    parser.add_argument("--version", default="1.0", help="package version for the ZIP name (default 1.0)")
    parser.add_argument("--content-version", type=int, default=1)
    parser.add_argument("--provenance", type=Path, help="JSON with licence, licenceUrl, rightsHolder, attribution, grantReference, grantScope")
    parser.add_argument("--email-policy", choices=POLICIES, default="redact",
                        help="plain-text e-mail addresses in content: redact (default; documentation domains and code are kept) "
                             "or keep (explicit operator decision; still reported). See privacy.py")
    args = parser.parse_args(argv)
    try:
        code, report = run(args.backup, args.out, args.key, args.code, args.version, args.content_version,
                           args.provenance, email_policy=args.email_policy)
    except UsageError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if report["status"] == "error":
        print(f"error: unexpected failure ({report['error']['exception']}); nothing was published; see {args.out / 'conversion-report.md'}",
              file=sys.stderr)
    else:
        completeness = report.get("completeness") or {}
        note = "" if not completeness or completeness.get("complete") else " (INCOMPLETE: partial or unsupported items, see the report)"
        print(f"{report['status']}{note}: see {args.out / 'conversion-report.md'}")
    return code

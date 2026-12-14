"""Does the EXISTING LMS-AH package validation accept what the converter produces?

This calls the importer's own validation functions (the same ones the dataset catalogue and the import job
use) on a throw-away copy of the generated ZIP. No database, Redis, tenant, worker or network is involved:
``import_validation.run_validation`` itself needs a database, so its database-free steps are called in the
same order with the real functions (inspect_archive, parse_manifest, check_manifest, extraction with CRC /
ratio / budget checks, magic-byte and body checks).

The test skips (it does not fail) when the backend source or its imports are not available, e.g. when the
converter is copied out of the repository. It never writes into the repository. The importer is imported
through ``importlib`` and left unmodified.
"""

import asyncio
import importlib
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any

from moodle_converter import cli
from moodle_converter.tests import fixtures as F

REPO = Path(__file__).resolve().parents[4]
# dummy values, only so that importing the backend's settings module does not fail; nothing connects
_DUMMY_ENV = {
    "DATABASE_URL": "postgresql+asyncpg://x:x@invalid.invalid:5432/x", "MIGRATION_DATABASE_URL": "postgresql+asyncpg://x:x@invalid.invalid:5432/x",
    "REDIS_URL": "redis://invalid.invalid:6379/15", "JWT_ACCESS_SECRET": "x" * 48, "JWT_REFRESH_SECRET": "y" * 48, "ENV": "test", "SMTP_HOST": "",
}


class ImporterCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        backend = REPO / "backend"
        if not (backend / "app" / "modules" / "lms").is_dir():
            raise unittest.SkipTest("backend source is not next to the converter")
        for key, value in _DUMMY_ENV.items():
            os.environ.setdefault(key, value)
        if str(backend) not in sys.path:
            sys.path.insert(0, str(backend))
        try:
            cls.fmt = importlib.import_module("app.modules.lms.import_format")
            cls.zr = importlib.import_module("app.modules.lms.services.zip_reader")
            cls.iv = importlib.import_module("app.modules.lms.services.import_validation")
            cls.dc = importlib.import_module("app.modules.lms.services.dataset_catalog")
            cls.storage_mod = importlib.import_module("app.core.storage")
        except Exception as exc:  # noqa: BLE001
            raise unittest.SkipTest(f"importer not importable here ({type(exc).__name__}: {exc})") from exc

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.n = 0

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # ------------------------------------------------------------------ helpers
    def convert(self, entries: dict[str, bytes], provenance: Path | None = None) -> Path:
        self.n += 1
        work = self.tmp / f"c{self.n}"
        work.mkdir()
        backup = work / "backup.mbz"
        backup.write_bytes(F.mbz(entries))
        code, report = cli.run(backup, work / "out", "synthetic-systems-101", "SYN-101", "1.0", 1, provenance)
        self.assertEqual(code, 0, report.get("failure") or report.get("refusal") or report.get("error"))
        return next((work / "out" / "build").glob("*.zip"))

    def validate(self, zip_path: Path) -> list[str]:
        return asyncio.run(self._validate(zip_path))

    async def _validate(self, zip_path: Path) -> list[str]:
        root = Path(tempfile.mkdtemp(prefix="imp-", dir=self.tmp))
        package = root / "pkg.zip"
        shutil.copyfile(zip_path, package)
        limits = self.zr.ZipLimits()  # the importer's defaults
        size = package.stat().st_size
        issues: list[str] = []
        checked = await self.dc._check_package(package, size, limits)  # the catalogue's "import-ready" decision
        issues += [f"catalogue {i.code}: {i.message}" for i in checked.issues]
        if checked.unreadable:
            issues.append("catalogue: unreadable")
        storage = self.storage_mod.LocalDiskStorage(root)
        try:
            inspection = await self.zr.inspect_archive(storage, "pkg.zip", size, limits)
            files = {e.path.casefold(): e for e in inspection.files}
            issues += [f"inspect {i.code}: {i.message}" for i in inspection.issues]
            entry = files.get(self.fmt.MANIFEST_NAME)
            if entry is None:
                return [*issues, "MANIFEST_MISSING"]
            raw = await self.zr.read_entry_bytes(storage, "pkg.zip", inspection, entry, limits, max_bytes=limits.max_manifest_bytes)
            manifest, manifest_issues = self.fmt.parse_manifest(raw)
            issues += [f"manifest {i.code}: {i.message}" for i in manifest_issues]
            if manifest is None:
                return issues
            cross, _summary = self.fmt.check_manifest(manifest, files, limits)
            issues += [f"cross {i.code}: {i.message}" for i in cross]
            if issues:
                return issues
            resources, bodies = self.iv._roles(manifest)
            scopes = self.iv._body_image_scopes(manifest, limits)
            budget = self.zr.ExtractionBudget(max_total=limits.max_total_bytes)
            staging = self.iv.Staging(storage)
            for item in inspection.files:
                dest = f"stage/{item.path}"
                try:
                    await self.iv._extract(storage, "pkg.zip", inspection, item, dest, limits, budget, staging)
                    await self.iv._check_extracted(storage, dest, item, item.path.casefold() in resources,
                                                   item.path.casefold() in bodies, scopes.get(item.path.casefold(), []), limits)
                except self.zr.EntryRejected as exc:
                    issues.append(f"entry {exc.code}: {exc.message} [{item.path}]")
        except (self.zr.ZipRejected, self.zr.EntryRejected) as exc:
            issues.append(f"{exc.code}: {exc.message}")
        return issues

    def mutated(self, source: Path, edit: Any) -> Path:
        self.n += 1
        target = self.tmp / f"mut{self.n}.zip"
        with zipfile.ZipFile(source) as zin:
            items = {i.filename: zin.read(i.filename) for i in zin.infolist()}
        items = edit(items)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zout:
            for name, data in sorted(items.items()):
                info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                info.external_attr = 0o644 << 16
                zout.writestr(info, data)
        return target

    # ------------------------------------------------------------------ acceptance
    def test_synthetic_course_is_accepted(self) -> None:
        self.assertEqual(self.validate(self.convert(F.synthetic_course())), [])

    def test_course_with_provenance_is_accepted(self) -> None:
        provenance = self.tmp / "rights.json"
        provenance.write_text(json.dumps({"licence": "CC-BY-4.0", "licenceUrl": "https://creativecommons.org/licenses/by/4.0/",
                                          "rightsHolder": "Synthetic Test Org", "attribution": "Synthetic", "grantReference": "TEST-1",
                                          "grantScope": "internal-only"}), encoding="utf-8")
        self.assertEqual(self.validate(self.convert(F.synthetic_course(), provenance)), [])

    def test_partially_converted_course_is_still_a_valid_package(self) -> None:
        entries = F.synthetic_course()
        entries.pop("files.xml")  # every file missing: only text lessons and links remain
        self.assertEqual(self.validate(self.convert(entries)), [])

    def test_redacted_and_split_content_is_valid(self) -> None:
        huge = "".join(f"<h2>Part {i}</h2><p>{'lorem ipsum dolor sit amet ' * 30} contact lecturer@northwind-synthetic-college.org</p>" for i in range(400))
        b = F.CourseBuilder()
        b.section(1, 0, "Intro", [11])
        b.activity(11, 1, "page", "Huge page", F._page("Huge page", huge))
        self.assertEqual(self.validate(self.convert(b.build())), [])

    # ------------------------------------------------------------------ the validator is not vacuous
    def test_validator_rejects_broken_variants_of_the_same_package(self) -> None:
        good = self.convert(F.synthetic_course())

        def owner(items: dict[str, bytes]) -> dict[str, bytes]:
            m = json.loads(items["manifest.json"])
            m["extensions"]["agnohireIngestion"]["owner"] = "x"
            items["manifest.json"] = json.dumps(m).encode()
            return items

        def extra(items: dict[str, bytes]) -> dict[str, bytes]:
            items["files/data/extra.csv"] = b"a,b\n"
            return items

        def bad_pdf(items: dict[str, bytes]) -> dict[str, bytes]:
            items[next(n for n in items if n.endswith(".pdf"))] = b"NOT A PDF" + b"\x00" * 20
            return items

        def http_link(items: dict[str, bytes]) -> dict[str, bytes]:
            m = json.loads(items["manifest.json"])
            for mod in m["course"]["modules"]:
                for sec in mod["sections"]:
                    for lesson in sec["lessons"]:
                        for res in lesson.get("resources", []):
                            if res["kind"] == "link":
                                res["url"] = "http://insecure.example.org/"
            items["manifest.json"] = json.dumps(m).encode()
            return items

        for label, edit in (("forbidden key", owner), ("unreferenced entry", extra), ("bad PDF bytes", bad_pdf), ("http link", http_link)):
            with self.subTest(label):
                self.assertNotEqual(self.validate(self.mutated(good, edit)), [], f"{label} was accepted")

    def test_existing_reference_package_passes_the_same_harness(self) -> None:
        references = sorted((REPO / "datasets" / "python-fundamentals" / "dist").glob("*.zip"))
        if not references:
            self.skipTest("no reference package in the repository")
        self.assertEqual(self.validate(references[0]), [])  # opened read-only; nothing is written next to it


if __name__ == "__main__":
    unittest.main()

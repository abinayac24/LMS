"""Stage 9: deterministic ZIP + SHA-256 sidecar, then integrity verification.

Same conventions as ``datasets/tools/build_dataset.py`` (sorted entries, fixed timestamp, 0644, deflate)
plus an explicit ``create_system`` so the bytes do not depend on the operating system. Byte-identical
output additionally needs the same Python/zlib build (compressed bytes can differ between zlib
versions); the content checksum in the manifest metadata does not depend on that.

The ZIP is written to ``<out>/build/``, never to a ``dist/`` folder: the catalogue only lists
``dist/*.zip``, so a converted package cannot appear in the catalogue before a person promotes it.
"""

import hashlib
import zipfile
from pathlib import Path
from typing import Any

FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_zip(package_dir: Path, target: Path) -> str:
    if target.exists():
        raise FileExistsError(f"{target} exists and is never overwritten")
    target.parent.mkdir(parents=True, exist_ok=True)
    paths = sorted((p for p in package_dir.rglob("*") if p.is_file()), key=lambda p: p.relative_to(package_dir).as_posix())
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            info = zipfile.ZipInfo(path.relative_to(package_dir).as_posix(), FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    digest = sha256_of(target)
    sidecar = target.with_name(target.name + ".sha256")
    sidecar.write_text(f"{digest}  {target.name}\n", encoding="ascii")
    return digest


def verify(target: Path, package_dir: Path, expected_files: list[dict[str, Any]], manifest_bytes: bytes,
           max_zip_bytes: int) -> list[dict[str, Any]]:
    """Integrity checks: [{name, ok, detail}]."""
    checks: list[dict[str, Any]] = []

    def record(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    size = target.stat().st_size
    record("zip size within the package limit", size <= max_zip_bytes, f"{size} bytes")
    sidecar = target.with_name(target.name + ".sha256")
    actual = sha256_of(target)
    try:
        declared = sidecar.read_text(encoding="ascii").split()[0]
    except (OSError, IndexError):
        declared = ""
    record("sidecar SHA-256 equals the ZIP's SHA-256", declared == actual, actual)
    expected = {f["path"]: f["sha256"] for f in expected_files}
    expected["manifest.json"] = hashlib.sha256(manifest_bytes).hexdigest()
    with zipfile.ZipFile(target) as archive:
        bad = archive.testzip()
        record("every ZIP entry passes its CRC check", bad is None, bad or "")
        names = archive.namelist()
        record("no duplicate ZIP entries", len(names) == len(set(names)))
        record("ZIP entries equal the package files", sorted(names) == sorted(expected), f"{len(names)} entries")
        mismatched = [n for n in names if n in expected and hashlib.sha256(archive.read(n)).hexdigest() != expected[n]]
        record("every ZIP entry matches its recorded SHA-256", not mismatched, ", ".join(mismatched[:5]))
    on_disk = {p.relative_to(package_dir).as_posix(): sha256_of(p) for p in package_dir.rglob("*") if p.is_file()}
    record("package directory matches the recorded checksums", on_disk == expected)
    return checks

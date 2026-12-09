"""Trusted authority layer: authenticated approval, protected source classification, revocation,
content-hash caching and the server-side scanner contract (no database; the trusted store is injected).

The scanner tests use clearly labelled STAND-IN executables that print ClamAV-shaped output. They prove
the integration contract and the fail-closed handling; they are NOT a malware scan and say nothing about
detection quality. A real ClamAV run is a separate operational check (docs/MOODLE_INTEGRATION_READINESS.md).
"""

import asyncio
import hashlib
import os
import stat
import zipfile
from pathlib import Path
from typing import Any

import pytest
from app.modules.lms.services import dataset_catalog as catalog
from app.modules.lms.services import dataset_governance as gov
from app.modules.lms.services import dataset_trust as trust_store
from app.modules.lms.services import malware_scanner as scanner

from tests.test_dataset_catalog_units import add, listing, manifest, settings_for, zip_bytes
from tests.test_dataset_governance_units import (
    SHA,
    authority,
    codes,
    evaluate,
    external_zip,
    ingestion,
    put_review,
    review,
    seal,
    trust_for,
)

pytestmark = pytest.mark.usefixtures("empty_trust")


# ---------------------------------------------------------------- authenticated approval (pure)
def test_review_json_alone_can_never_approve_an_external_package() -> None:
    """A perfect, sealed review.json whose free-text reviewer says 'approved' is NOT an approval."""
    rec = review()
    g = evaluate(rec, auth=gov.EMPTY_AUTHORITY)
    assert not g.approved and g.gates["approval"] == "pending" and g.gates["scan"] == "pending"
    assert {"GOVERNANCE_APPROVAL", "GOVERNANCE_SCAN"} <= set(g.problem_codes())
    assert rec["review"]["status"] == "approved"  # ...and still it does not count


def test_an_authenticated_decision_is_required_and_recorded() -> None:
    g = evaluate()
    assert g.approved
    a = g.summary["approval"]
    assert a["authenticated"] is True and a["reviewer"] == "reviewer@example.org" and a["reason"]
    assert g.summary["serverScan"]["status"] == "clean"


@pytest.mark.parametrize("verdict", ["rejected", "revoked"])
def test_rejected_or_revoked_decisions_block(verdict: str) -> None:
    g = evaluate(auth=authority(review(), decision=verdict))
    assert not g.approved and g.gates["approval"] == "blocked"
    if verdict == "revoked":
        assert g.status == "revoked" and g.problem_codes() == ("GOVERNANCE_REVOKED",)
        assert g.summary["revoked"] is True


def test_an_approval_goes_stale_when_the_review_record_changes() -> None:
    approved_on = review()
    changed = review(seal=False)
    changed["rights"]["licence"] = "CC-BY-SA-4.0"
    changed = seal(changed)
    g = evaluate(changed, auth=authority(approved_on))  # decision was made on the other record
    assert not g.approved and "APPROVAL_STALE" in codes(g)


def test_an_approval_goes_stale_when_the_package_changes() -> None:
    other = "b" * 64
    g = evaluate(review(other), sha=other, auth=authority(review(), sha=SHA))
    assert not g.approved and "APPROVAL_STALE" in codes(g)


@pytest.mark.parametrize(
    ("scan", "expected"),
    [
        (None, "SERVER_SCAN_MISSING"),
        ("infected", "SERVER_SCAN_INFECTED"),
        ("failed", "SERVER_SCAN_FAILED"),
        ("unavailable", "SERVER_SCAN_UNAVAILABLE"),
        ("inconclusive", "SERVER_SCAN_INCONCLUSIVE"),
    ],
)
def test_any_scan_result_but_clean_blocks(scan: str | None, expected: str) -> None:
    g = evaluate(auth=authority(review(), scan=scan))
    assert not g.approved and expected in codes(g) and g.gates["scan"] != "approved"


def test_a_scan_of_another_package_or_an_unapproved_scanner_does_not_count() -> None:
    a = authority(review())
    stale = gov.Authority(
        a.registration,
        a.decision,
        {**a.scan, "packageSha256": "c" * 64},
        a.strict,
        a.available,  # type: ignore[dict-item]
    )
    assert "SERVER_SCAN_STALE" in codes(evaluate(auth=stale))
    other = gov.Authority(
        a.registration,
        a.decision,
        {**a.scan, "scannerName": "homebrew"},
        a.strict,
        a.available,  # type: ignore[dict-item]
    )
    assert "SERVER_SCAN_INVALID" in codes(evaluate(auth=other))


# ---------------------------------------------------------------- protected source classification
def test_registry_makes_a_marker_free_package_external() -> None:
    """The bypass: strip every marker from package, catalog.json and folder. The registry still governs it."""
    stripped = dict(extensions=None, review_present=False, review=None, declared_source=None)
    assert (
        gov.evaluate(package_sha256=SHA, **stripped).status == "not_required"
    )  # nothing registered
    reg = authority(None, registered=True, decision=None, scan=None)
    g = gov.evaluate(package_sha256=SHA, authority=reg, **stripped)
    assert g.required and not g.approved and "GOVERNANCE_REVIEW_MISSING" in g.problem_codes()


def test_a_registered_source_must_match_review_and_catalog_declarations() -> None:
    rec = review(seal=False)
    rec["source"] = {"type": "moodle_backup", "reference": "some-other-backup"}
    g = evaluate(seal(rec), auth=authority(rec, registered=True))
    assert g.status == "invalid" and "SOURCE_MISMATCH" in codes(g)
    g2 = evaluate(
        declared={"type": "moodle_backup", "reference": "tampered"},
        auth=authority(review(), registered=True),
    )
    assert g2.status == "invalid" and "SOURCE_MISMATCH" in codes(g2)
    assert evaluate(auth=authority(review(), registered=True)).approved


def test_strict_mode_blocks_unclassified_and_accepts_pinned_native() -> None:
    bare = dict(extensions=None, review_present=False, review=None)
    g = gov.evaluate(package_sha256=SHA, authority=gov.Authority(strict=True), **bare)
    assert g.problem_codes() == ("GOVERNANCE_UNCLASSIFIED",) and not g.approved
    pin = gov.Authority(
        registration={"classification": "native", "packageSha256": SHA}, strict=True
    )
    assert gov.evaluate(package_sha256=SHA, authority=pin, **bare).approved
    moved = gov.evaluate(
        package_sha256="d" * 64, authority=pin, **bare
    )  # bytes changed after pinning
    assert not moved.approved


def test_unreadable_trust_store_blocks_everything() -> None:
    g = gov.evaluate(
        package_sha256=SHA,
        extensions=None,
        review_present=False,
        review=None,
        authority=gov.Authority(available=False),
    )
    assert not g.approved and g.problem_codes() == ("GOVERNANCE_TRUST_UNAVAILABLE",)


def test_worker_gate_follows_the_newest_decision() -> None:
    rec = review()
    ok = trust_for("k", SHA, rec)
    assert trust_store.import_allowed(ok, "k", SHA)
    assert not trust_store.import_allowed(ok, "k", "e" * 64)  # a different package
    assert not trust_store.import_allowed(trust_for("k", SHA, rec, decision="revoked"), "k", SHA)
    assert not trust_store.import_allowed(trust_store.UNAVAILABLE, "k", SHA)
    assert trust_store.import_allowed(trust_store.Trust(), "native", SHA)  # nothing registered


# ---------------------------------------------------------------- catalogue wiring
def _external(tmp_path: Path) -> tuple[Path, str, dict[str, Any]]:
    path = add(tmp_path, "moodle-conv", external_zip())
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    rec = review(sha)
    put_review(tmp_path, "moodle-conv", rec)
    return path, sha, rec


def test_revocation_blocks_the_next_catalogue_build_immediately(tmp_path: Path) -> None:
    _, sha, rec = _external(tmp_path)
    with trust_store.override(trust_for("moodle-conv", sha, rec)):
        assert listing(tmp_path)["moodle-conv"].import_ready
    with trust_store.override(trust_for("moodle-conv", sha, rec, decision="revoked")):
        e = listing(tmp_path)["moodle-conv"]
        assert not e.import_ready and "GOVERNANCE_REVOKED" in e.problems and e.as_default() is None
        assert e.governance and e.governance["revoked"] is True
        assert asyncio.run(catalog.alist_default_datasets(settings_for(tmp_path))) == []
    assert catalog.PROBLEM_MESSAGES["GOVERNANCE_REVOKED"]


def test_a_registered_package_with_every_marker_removed_is_still_governed(tmp_path: Path) -> None:
    add(tmp_path, "moodle-conv", zip_bytes(manifest()))  # no ingestion block, no review, no source
    plain = listing(tmp_path)["moodle-conv"]
    assert plain.import_ready  # unregistered and unmarked: native (the documented residual)
    reg = trust_store.Trust(
        registrations={
            "moodle-conv": {
                "classification": "external",
                "sourceType": "moodle_backup",
                "sourceReference": "backup-0123456789ab",
            }
        }
    )
    with trust_store.override(reg):
        e = listing(tmp_path)["moodle-conv"]
    assert not e.import_ready and "GOVERNANCE_REVIEW_MISSING" in e.problems


def test_trust_failure_makes_the_whole_catalogue_unimportable(tmp_path: Path) -> None:
    add(tmp_path, "native-course")
    with trust_store.override(trust_store.UNAVAILABLE):
        e = listing(tmp_path)["native-course"]
    assert not e.import_ready and "GOVERNANCE_TRUST_UNAVAILABLE" in e.problems


def test_same_size_same_mtime_replacement_is_detected_by_content_hash(tmp_path: Path) -> None:
    """The old cache key (path, size, mtime) would have served the first verdict."""
    path = add(
        tmp_path, "native-course", zip_bytes(manifest(), {"files/a.pdf": b"%PDF-1.4\n" + b"1" * 64})
    )
    first = listing(tmp_path)["native-course"]
    st = path.stat()
    new = zip_bytes(manifest(), {"files/a.pdf": b"%PDF-1.4\n" + b"2" * 64})
    path.write_bytes(new)
    sidecar = path.with_name(path.name + ".sha256")
    sidecar.write_text(f"{hashlib.sha256(new).hexdigest()}  {path.name}\n", encoding="utf-8")
    if len(new) == st.st_size:  # same size is the point; force the same mtime too
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
    second = listing(tmp_path)["native-course"]
    assert second.sha256 == hashlib.sha256(new).hexdigest() != first.sha256


# ---------------------------------------------------------------- scanner contract (stand-in executables)
def _standin(tmp_path: Path, mode: str, banner: str = "ClamAV 1.4.0-standin/27000/test") -> Path:
    body = {
        "clean": 'n=$(find "$last" -type f | wc -l); echo "Scanned files: $n"; echo "Infected files: 0"; exit 0',
        "infected": 'echo "$last/files/x.bin: Eicar-Test-Signature FOUND"; echo "Scanned files: 1"; echo "Infected files: 1"; exit 1',
        "error": 'echo "ERROR: cannot open database"; exit 2',
        "empty": 'echo "Scanned files: 0"; echo "Infected files: 0"; exit 0',
        "garbage": 'echo "ok"; exit 0',
    }[mode]
    script = tmp_path / f"standin-{mode}"
    script.write_text(
        f'#!/bin/sh\nif [ "$1" = "--version" ]; then echo "{banner}"; exit 0; fi\nfor a; do last="$a"; done\n{body}\n',
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    if not os.access(script, os.X_OK):  # noexec temp dir
        pytest.skip("temp directory is not executable")
    return script


def _zip(tmp_path: Path, members: dict[str, bytes] | None = None) -> Path:
    path = tmp_path / "pkg.zip"
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in (members or {"manifest.json": b"{}", "files/a.txt": b"hello"}).items():
            zf.writestr(name, data)
    return path


def _scan(
    tmp_path: Path, binary: str | Path, scanner_name: str = "clamav", pkg: Path | None = None
) -> scanner.ScanResult:
    s = settings_for(tmp_path).model_copy(
        update={"malware_scanner": scanner_name, "malware_scanner_bin": str(binary)}
    )
    return asyncio.run(scanner.scan_package(pkg or _zip(tmp_path), s))


def test_standin_clean_scan_records_name_version_counts_and_evidence(tmp_path: Path) -> None:
    r = _scan(tmp_path, _standin(tmp_path, "clean"))
    assert r.clean and r.scanner_name == "clamav" and r.scanner_version.startswith("ClamAV ")  # type: ignore[union-attr]
    assert (
        r.files_scanned == 2
        and r.infected_count == 0
        and r.evidence["mode"] == "extracted-contents"
    )


def test_standin_infected_scan_is_infected_with_signature_evidence(tmp_path: Path) -> None:
    r = _scan(tmp_path, _standin(tmp_path, "infected"))
    assert r.status == "infected" and r.infected_count == 1 and not r.clean
    assert r.evidence["detections"][0]["signature"] == "Eicar-Test-Signature"


@pytest.mark.parametrize(
    ("mode", "expected"), [("error", "failed"), ("garbage", "failed"), ("empty", "inconclusive")]
)
def test_standin_failures_never_count_as_clean(tmp_path: Path, mode: str, expected: str) -> None:
    r = _scan(tmp_path, _standin(tmp_path, mode))
    assert r.status == expected and not r.clean


def test_missing_disabled_or_unrecognised_scanner_is_unavailable(tmp_path: Path) -> None:
    assert _scan(tmp_path, tmp_path / "does-not-exist").status == "unavailable"
    assert (
        _scan(tmp_path, _standin(tmp_path, "clean"), scanner_name="disabled").status
        == "unavailable"
    )
    assert (
        _scan(tmp_path, _standin(tmp_path, "clean", banner="NotAScanner 1")).status == "unavailable"
    )


@pytest.mark.parametrize(
    "members",
    [{"../escape.txt": b"x"}, {"/abs.txt": b"x"}, {"a\\b.txt": b"x"}],
)
def test_unsafe_archives_are_not_extracted_or_scanned(
    tmp_path: Path, members: dict[str, bytes]
) -> None:
    r = _scan(tmp_path, _standin(tmp_path, "clean"), pkg=_zip(tmp_path, members))
    assert r.status == "failed" and "extracted safely" in r.evidence["reason"]
    assert not (tmp_path.parent / "escape.txt").exists()


def test_a_corrupt_zip_fails_the_scan(tmp_path: Path) -> None:
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"not a zip")
    assert _scan(tmp_path, _standin(tmp_path, "clean"), pkg=bad).status == "failed"


def test_ingestion_helper_is_importable() -> None:
    assert ingestion()  # keeps the shared helper import honest


# ---------------------------------------------------------------- strict mode: native pins per version
V1, V2 = "a" * 64, "b" * 64
BARE = dict(extensions=None, review_present=False, review=None)


def _pins(*shas: str) -> trust_store.Trust:
    return trust_store.Trust(registrations={}, native_pins={"py-101": frozenset(shas)}, strict=True)


def test_native_pins_are_per_package_version() -> None:
    t = _pins(V1)
    ok = gov.evaluate(package_sha256=V1, authority=t.authority_for("py-101", V1), **BARE)
    assert ok.approved
    # a new native version is not trusted until somebody pins it as well
    new = gov.evaluate(package_sha256=V2, authority=t.authority_for("py-101", V2), **BARE)
    assert not new.approved and new.problem_codes() == ("GOVERNANCE_UNCLASSIFIED",)
    both = _pins(V1, V2)
    assert gov.evaluate(
        package_sha256=V2, authority=both.authority_for("py-101", V2), **BARE
    ).approved


def test_a_pin_does_not_carry_over_to_another_dataset_key() -> None:
    t = _pins(V1)
    other = gov.evaluate(package_sha256=V1, authority=t.authority_for("other", V1), **BARE)
    assert not other.approved and other.problem_codes() == ("GOVERNANCE_UNCLASSIFIED",)


def test_without_strict_mode_unmarked_packages_stay_unaffected() -> None:
    g = gov.evaluate(package_sha256=V1, authority=gov.Authority(strict=False), **BARE)
    assert g.status == "not_required" and g.approved


def test_external_package_needs_approval_even_when_strict_and_pinned_elsewhere() -> None:
    # marker-free but registered external: pins of the same key do not approve it
    t = trust_store.Trust(
        registrations={
            "x": {
                "classification": "external",
                "sourceType": "moodle_backup",
                "sourceReference": "backup-0123456789ab",
            }
        },
        native_pins={"x": frozenset({V1})},
        strict=True,
    )
    g = gov.evaluate(package_sha256=V2, authority=t.authority_for("x", V2), **BARE)
    assert not g.approved


# ---------------------------------------------------------------- clamd mode (in-process fake daemon)
# A protocol double, NOT a malware scan: it proves INSTREAM framing, parsing and fail-closed handling.
async def _fake_clamd(
    replies: dict[str, bytes], banner: bytes = b"ClamAV 1.4.7/28203/Sun Dec  6 06:28:47 2026\0"
):
    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        cmd = await reader.readuntil(b"\0")
        if cmd == b"zVERSION\0":
            writer.write(banner)
        else:
            assert cmd == b"zINSTREAM\0"
            data = b""
            while True:
                (n,) = __import__("struct").unpack("!I", await reader.readexactly(4))
                if n == 0:
                    break
                data += await reader.readexactly(n)
            reply = next((r for k, r in replies.items() if k.encode() in data), b"stream: OK\0")
            writer.write(reply)
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    return server, server.sockets[0].getsockname()[1]


def _clamd_scan(
    tmp_path: Path,
    replies: dict[str, bytes],
    members: dict[str, bytes] | None = None,
    banner: bytes | None = None,
) -> scanner.ScanResult:
    async def run() -> scanner.ScanResult:
        kw = {"banner": banner} if banner is not None else {}
        server, port = await _fake_clamd(replies, **kw)
        try:
            s = settings_for(tmp_path).model_copy(
                update={
                    "malware_scanner": "clamd",
                    "malware_clamd_host": "127.0.0.1",
                    "malware_clamd_port": port,
                }
            )
            return await scanner.scan_package(_zip(tmp_path, members), s)
        finally:
            server.close()
            await server.wait_closed()

    return asyncio.run(run())


def test_clamd_clean_records_engine_and_definition_versions() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        r = _clamd_scan(Path(d), {})
    assert r.clean and r.files_scanned == 2 and r.scanner_name == "clamav"
    assert (
        r.evidence["engineVersion"] == "ClamAV 1.4.7" and r.evidence["definitionVersion"] == "28203"
    )
    assert (
        r.evidence["definitionDate"]
        and r.evidence["scannedAt"]
        and r.evidence["mode"] == "clamd-instream"
    )


def test_clamd_detection_is_infected_with_signature() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        r = _clamd_scan(
            Path(d),
            {"BADBYTES": b"stream: Eicar-Test-Signature FOUND\0"},
            {"manifest.json": b"{}", "f.txt": b"BADBYTES"},
        )
    assert r.status == "infected" and r.infected_count == 1
    assert r.evidence["detections"] == [{"file": "f.txt", "signature": "Eicar-Test-Signature"}]


@pytest.mark.parametrize("reply", [b"INSTREAM size limit exceeded. ERROR\0", b"garbage\0"])
def test_clamd_error_replies_fail_closed(reply: bytes) -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        r = _clamd_scan(Path(d), {"hello": reply})
    assert r.status == "failed" and not r.clean


def test_clamd_unreachable_or_not_clamav_is_unavailable() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        wrong = _clamd_scan(Path(d), {}, banner=b"something else\0")
        assert wrong.status == "unavailable" and not wrong.clean
        s = settings_for(Path(d)).model_copy(
            update={
                "malware_scanner": "clamd",
                "malware_clamd_host": "127.0.0.1",
                "malware_clamd_port": 1,
            }
        )
        down = asyncio.run(scanner.scan_package(_zip(Path(d)), s))
    assert down.status == "unavailable" and not down.clean

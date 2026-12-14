"""Archive inspection and extraction refuse hostile input (synthetic archives only)."""

import io
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

from moodle_converter.archive import extract
from moodle_converter.errors import ConversionRefused
from moodle_converter.limits import Limits
from moodle_converter.tests.fixtures import mbz, synthetic_course, tar_gz, zip_bytes


class ArchiveTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.n = 0

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def extract_bytes(self, data: bytes, limits: Limits | None = None):  # type: ignore[no-untyped-def]
        self.n += 1
        path = self.tmp / f"b{self.n}.mbz"
        path.write_bytes(data)
        return extract(path, self.tmp / f"work{self.n}", limits or Limits())

    def assertRefused(self, code: str, data: bytes, limits: Limits | None = None) -> None:  # noqa: N802
        with self.assertRaises(ConversionRefused) as caught:
            self.extract_bytes(data, limits)
        self.assertEqual(caught.exception.code, code, caught.exception.message)

    def test_synthetic_backup_extracts(self) -> None:
        result = self.extract_bytes(mbz(synthetic_course()))
        self.assertEqual(result.archive_format, "tar.gz")
        self.assertIn("moodle_backup.xml", result.files)
        self.assertNotIn(".ARCHIVE_INDEX", result.files)  # accepted but never extracted

    def test_path_traversal(self) -> None:
        self.assertRefused("PATH_TRAVERSAL", tar_gz([("../evil.txt", b"x", "file")]))
        self.assertRefused("PATH_TRAVERSAL", tar_gz([("course/../../evil.txt", b"x", "file")]))

    def test_absolute_and_backslash_paths(self) -> None:
        self.assertRefused("PATH_ABSOLUTE", tar_gz([("/etc/evil.txt", b"x", "file")]))
        self.assertRefused("UNSAFE_PATH", tar_gz([("course\\evil.txt", b"x", "file")]))
        self.assertRefused("PATH_ABSOLUTE", zip_bytes([("C:/evil.txt", b"x", 0o100644)]))

    def test_unsafe_filenames(self) -> None:
        self.assertRefused("UNSAFE_FILENAME", tar_gz([("course/a b.xml", b"x", "file")]))
        self.assertRefused("UNSAFE_FILENAME", tar_gz([("con.xml", b"x", "file")]))
        self.assertRefused("UNSAFE_FILENAME", tar_gz([(".hidden", b"x", "file")]))

    def test_links_and_special_files(self) -> None:
        self.assertRefused("SYMLINK_FORBIDDEN", tar_gz([("link", "/etc/passwd", "symlink")]))
        self.assertRefused("HARDLINK_FORBIDDEN", tar_gz([("a.txt", b"x", "file"), ("b.txt", "a.txt", "hardlink")]))
        self.assertRefused("ENTRY_TYPE_FORBIDDEN", tar_gz([("pipe", None, "fifo")]))
        self.assertRefused("SYMLINK_FORBIDDEN", zip_bytes([("link", b"/etc/passwd", 0o120777)]))

    def test_duplicates_and_conflicts(self) -> None:
        self.assertRefused("DUPLICATE_ENTRY", tar_gz([("a.xml", b"1", "file"), ("a.xml", b"2", "file")]))
        self.assertRefused("DUPLICATE_ENTRY", tar_gz([("A.xml", b"1", "file"), ("a.xml", b"2", "file")]))
        self.assertRefused("PATH_CONFLICT", tar_gz([("a", b"1", "file"), ("a/b.xml", b"2", "file")]))
        self.assertRefused("PATH_CONFLICT", tar_gz([("a/b.xml", b"1", "file"), ("a", b"2", "file")]))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # zipfile warns about the duplicate it is asked to write
            data = zip_bytes([("a.xml", b"1", 0o100644), ("a.xml", b"2", 0o100644)])
        self.assertRefused("DUPLICATE_ENTRY", data)

    def test_entry_count_limit(self) -> None:
        entries = [(f"f{i}.txt", b"x", "file") for i in range(10)]
        self.assertRefused("TOO_MANY_ENTRIES", tar_gz(entries), Limits(max_entries=5))

    def test_expanded_size_limit(self) -> None:
        self.assertRefused("ARCHIVE_EXPANDS_TOO_MUCH", tar_gz([("big.txt", b"x" * 5000, "file")]), Limits(max_total_bytes=1000))

    def test_compression_ratio_bomb(self) -> None:
        bomb = tar_gz([("zeros.txt", b"\x00" * (5 * 1024 * 1024), "file")])
        self.assertRefused("COMPRESSION_RATIO", bomb, Limits(ratio_slack=0))
        zbomb = zip_bytes([("zeros.txt", b"\x00" * (5 * 1024 * 1024), 0o100644)])
        # the fixture must be genuinely DEFLATE-compressed, otherwise there is no ratio to detect
        with zipfile.ZipFile(io.BytesIO(zbomb)) as archive:
            info = archive.infolist()[0]
        self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
        self.assertGreater(info.file_size, 100 * info.compress_size)
        self.assertRefused("COMPRESSION_RATIO", zbomb, Limits(ratio_slack=0))

    def test_stored_entries_have_no_ratio_to_detect(self) -> None:
        stored = zip_bytes([("zeros.txt", b"\x00" * (5 * 1024 * 1024), 0o100644)], compress=zipfile.ZIP_STORED)
        result = self.extract_bytes(stored, Limits(ratio_slack=0))
        self.assertEqual(result.entry_count, 1)  # not a bomb: its size really is 5 MiB on disk

    def test_archive_size_limit(self) -> None:
        self.assertRefused("ARCHIVE_TOO_LARGE", mbz(synthetic_course()), Limits(max_archive_bytes=100))

    def test_not_an_archive(self) -> None:
        self.assertRefused("UNSUPPORTED_ARCHIVE", b"this is plain text, not a backup")

    def test_corrupt_gzip(self) -> None:
        self.assertRefused("ARCHIVE_CORRUPT", b"\x1f\x8b\x08\x00garbage-that-is-not-deflate")

    def test_oversized_blob_is_skipped_not_extracted(self) -> None:
        blob = "files/ab/" + "ab" * 20
        result = self.extract_bytes(tar_gz([(blob, b"y" * 4096, "file")]), Limits(max_entry_bytes=1024))
        self.assertIn(blob, result.oversized)
        self.assertNotIn(blob, result.files)

    def test_nested_archive_is_never_opened(self) -> None:
        inner = mbz({"moodle_backup.xml": b"<x/>"})
        result = self.extract_bytes(tar_gz([("files/cd/" + "cd" * 20, inner, "file")]))
        self.assertEqual(len(result.files), 1)  # extracted as an opaque blob only
        self.assertTrue(result.heads["files/cd/" + "cd" * 20].startswith(b"\x1f\x8b"))


if __name__ == "__main__":
    unittest.main()

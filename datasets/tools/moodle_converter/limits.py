"""Resource limits. Archive limits are generous multiples of the import policy (a backup carries data
that is never converted); package limits mirror ``datasets/PACKAGE_STANDARD.md`` and the importer
defaults (the importer stays authoritative)."""

from dataclasses import dataclass

MIB = 1024 * 1024


@dataclass(frozen=True)
class Limits:
    # ---- the backup archive
    max_archive_bytes: int = 1024 * MIB  # compressed .mbz
    max_entries: int = 20_000
    max_total_bytes: int = 4096 * MIB  # sum of member sizes once expanded
    max_ratio: int = 100  # expanded / compressed (whole archive; per entry for zip)
    ratio_slack: int = 1 * MIB  # tiny archives compress extremely well
    max_entry_bytes: int = 512 * MIB  # a larger files/ blob is not extracted (reported)
    max_path_chars: int = 512
    max_path_depth: int = 12
    # ---- XML
    max_xml_bytes: int = 64 * MIB
    max_xml_depth: int = 64
    max_xml_elements: int = 2_000_000
    # ---- HTML conversion
    max_html_nodes: int = 200_000
    max_html_depth: int = 256
    # ---- the produced package (PACKAGE_STANDARD.md / importer defaults)
    package_max_file_bytes: int = 100 * MIB
    package_max_video_bytes: int = 50 * MIB
    package_max_zip_bytes: int = 200 * MIB
    package_max_entries: int = 2000
    package_max_manifest_bytes: int = 1 * MIB
    max_resources_per_lesson: int = 20
    max_markdown_chars: int = 100_000
    max_body_bytes: int = 400 * 1024
    max_title_chars: int = 200
    max_description_chars: int = 2000
    max_course_description_chars: int = 10_000
    max_url_chars: int = 2000
    max_modules: int = 200
    max_sections_per_module: int = 100
    max_lessons: int = 500
    package_max_path_chars: int = 240
    package_max_path_depth: int = 8

#!/usr/bin/env python3
"""Entry point for the offline Moodle converter (see moodle_converter/README.md).

    python datasets/tools/moodle_convert.py BACKUP.mbz --out OUT_DIR --key KEY [--code CODE]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from moodle_converter.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())

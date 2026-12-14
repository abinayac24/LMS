#!/usr/bin/env python3
"""Author helper: replace the output placeholder ``"@@"`` of an example with what the real runtime printed.

    python datasets/tools/course_gen.py datasets/courses/<key>
    python datasets/tools/programming_verify.py datasets/courses/<key>      # placeholder examples fail
    python datasets/tools/autofill_output.py datasets/courses/<key> src/m03.py

The author must READ the printed output and confirm it is what the lesson text promises; the normal
verification run afterwards then re-executes everything against the stored text. Matches examples by their
unique name: ``C("name", source, "@@", ...)``. Prints every filled output for review.
"""
import json
import re
import sys
from pathlib import Path

ds, target = Path(sys.argv[1]).resolve(), Path(sys.argv[1]).resolve() / sys.argv[2]
index = json.loads((ds / "verify" / "index.json").read_text())
text = target.read_text(encoding="utf-8")
filled = 0
for ex in index["examples"]:
    if not ex["runnable"]:
        continue
    vdir = ds / "verify" / ex["id"]
    if (vdir / "expected.txt").read_text().strip() != "@@":
        continue
    actual = (vdir / "actual.txt").read_text(encoding="utf-8").rstrip("\n")
    m = re.search(r'C\(\s*"' + re.escape(ex["name"]) + r'"', text)
    if not m:
        print(f"!! cannot locate example {ex['name']!r} in {target.name}")
        continue
    pos = text.find('"@@"', m.end())
    if pos < 0:
        print(f"!! no placeholder after {ex['name']!r}")
        continue
    if '"""' in actual:
        print(f"!! {ex['name']!r}: output contains triple quotes")
        continue
    text = text[:pos] + 'r"""\n' + actual + '\n"""' + text[pos + 4:]
    filled += 1
    print(f"--- {ex['id']} {ex['name']}\n{actual}")
target.write_text(text, encoding="utf-8", newline="\n")
print(f"filled {filled}")

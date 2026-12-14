"""Compares each ```python block with the ```text output block that directly follows it in the
lesson Markdown (blocks of a lesson share one namespace, in order). Prints mismatches only."""

import contextlib
import io
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAIR = re.compile(r"```python\n(.*?)```(\n\n(?:Output[^\n]*:\n\n)?```text\n(.*?)```)?", re.S)
checked = mismatched = 0
for md in sorted((ROOT / "package" / "lessons").rglob("*.md")):
    if "knowledge-check" in md.name:
        continue
    ns: dict = {"__name__": "__main__"}
    with tempfile.TemporaryDirectory() as tmp:
        cwd = os.getcwd()
        os.chdir(tmp)
        try:
            for m in PAIR.finditer(md.read_text(encoding="utf-8")):
                code, _, expected = m.group(1), m.group(2), m.group(3)
                if "input(" in code:
                    continue
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    exec(compile(code, str(md), "exec"), ns)
                if expected is not None:
                    checked += 1
                    got = [l.rstrip() for l in buf.getvalue().rstrip("\n").split("\n")]
                    want = [l.rstrip() for l in expected.rstrip("\n").split("\n")]
                    if got != want:
                        mismatched += 1
                        print("MISMATCH", md.name)
                        print("  expected:", want[:6])
                        print("  actual:  ", got[:6])
        finally:
            os.chdir(cwd)
print(f"compared {checked} output blocks, {mismatched} mismatches")

"""Runs the fenced ```python blocks of the lesson Markdown (concept and exercise lessons) to make
sure the examples execute without errors. Blocks of one lesson run together, in order, in a fresh
temporary folder. Blocks containing input( are skipped. Prints each lesson's stdout to the log so
the shown outputs can be compared. No application code is imported."""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"```python\n(.*?)```", re.S)
bad = 0
total = 0
log = []
for md in sorted((ROOT / "package" / "lessons").rglob("*.md")):
    name = md.name
    if "knowledge-check" in name:
        continue
    blocks = [b for b in FENCE.findall(md.read_text(encoding="utf-8")) if "input(" not in b]
    if not blocks:
        continue
    code = "\n\n".join(blocks)
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(
            [sys.executable, "-I", "-c", code],
            cwd=tmp, capture_output=True, text=True, timeout=30,
        )
    total += 1
    status = "OK  " if r.returncode == 0 else "FAIL"
    if r.returncode != 0:
        bad += 1
    log.append(f"{status} {md.relative_to(ROOT).as_posix()} ({len(blocks)} blocks)")
    if r.returncode != 0:
        log.append(r.stderr.strip()[-600:])
    log.append("--- stdout ---\n" + r.stdout.rstrip() + "\n")
out = ROOT / "reports" / "code-check-log.txt"
out.parent.mkdir(exist_ok=True)
header = f"Python {sys.version.split()[0]}: {total - bad}/{total} lesson snippet groups ran without error\n\n"
out.write_text(header + "\n".join(log), encoding="utf-8")
print(header.strip())
for line in log:
    if line.startswith(("FAIL",)) or "Error" in line[:80]:
        print(line)

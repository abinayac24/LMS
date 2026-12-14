#!/usr/bin/env python3
"""Compile/run every runnable example of a programming course in a throw-away Docker container and compare
its output with the expected output written in the lesson.

    python datasets/tools/programming_verify.py datasets/courses/<key> [--only m01-l02-c1]

Reads ``<dataset>/verify/`` (made by ``course_gen.py``), writes ``<dataset>/verify/results.json`` and
``<dataset>/VALIDATION.md``-ready numbers. Containers run with ``--network none`` (examples never reach the
network), a memory cap, and are removed afterwards. Nothing touches a database or the LMS.

Check modes (``meta.json`` ``check``): exact (trailing blanks ignored), lines (every expected line appears in
order), none (only a zero exit status). ``expect_fail``: the example demonstrates a compile/runtime error and
must exit non-zero.
"""

import json
import subprocess
import sys
import time
from pathlib import Path

TIMEOUT = 30

# language -> (image, per-example shell snippet; $F = source file name, run inside /w/<id>)
RUNNERS: dict[str, tuple[str, str, str]] = {
    "cpp": ("gcc:13", "g++ --version | head -1",
            'g++ -std=c++20 -Wall -Wextra -pthread -o /tmp/a "$F" 2>&1 && timeout {t} /tmp/a "$@"'),
    "js": ("node:22-alpine", "node --version",
           'timeout {t} node "$F" "$@"'),
    "php": ("php:8.3-cli-alpine", "php --version | head -1",
            'timeout {t} php "$F" "$@"'),
    "go": ("golang:1.22-alpine", "go version",
           'cp "$F" /tmp/g/main.go && cd /tmp/g && timeout {t} go run main.go "$@"'),
    "rs": ("rust:1-alpine", "rustc --version",
           'rustc --edition 2021 -o /tmp/a "$F" 2>&1 && timeout {t} /tmp/a "$@"'),
    "swift": ("swift:5.10-jammy", "swift --version 2>&1 | head -1",
              'swiftc -o /tmp/a "$F" 2>&1 && timeout {t} /tmp/a "$@"'),
    "R": ("rocker/tidyverse:4.4.1", "R --version | head -1",
          'timeout {t} Rscript "$F" "$@"'),
    "cs": ("mcr.microsoft.com/dotnet/sdk:8.0", "dotnet --version",
           'cp "$F" /tmp/p/Program.cs && cd /tmp/p && dotnet build -nologo -v q -clp:NoSummary -o /tmp/p/out >/tmp/b.log 2>&1 '
           '|| {{ grep -E "error|warn" /tmp/b.log | sed "s#/tmp/p/##" | sort -u; exit 1; }}; cd /w/$ID && timeout {t} dotnet /tmp/p/out/p.dll "$@"'),
    "kt": ("lms-kotlin-runner:2.0.21", "kotlinc -version 2>&1",
           'rm -rf /tmp/out && kotlinc "$F" -cp /opt/kx/kotlinx-coroutines-core-jvm.jar -nowarn -d /tmp/out 2>&1 && '
           'timeout {t} java -cp /tmp/out:/opt/kx/kotlinx-coroutines-core-jvm.jar:/opt/kotlinc/lib/kotlin-stdlib.jar '
           '"$(basename "$F" .kt | sed "s/^./\\U&/")Kt" "$@"'),
}
PREP = {
    "go": "mkdir -p /tmp/g && cd /tmp/g && go mod init example >/dev/null 2>&1",
    "cs": "mkdir -p /tmp/p && cd /tmp/p && dotnet new console -n p -o . --force >/dev/null 2>&1 && "
          "sed -i 's#<Nullable>enable</Nullable>#<Nullable>enable</Nullable><TreatWarningsAsErrors>false</TreatWarningsAsErrors>#' p.csproj && "
          "dotnet build -nologo -v q -o /tmp/p/out >/dev/null 2>&1",
}


def norm(text: str) -> list[str]:
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def compare(mode: str, expected: str, actual: str) -> bool:
    e, a = norm(expected), norm(actual)
    if mode == "exact":
        return e == a
    if mode == "lines":
        it = iter(a)
        return all(any(line == x for x in it) for line in e if line)
    return True


def run_sql(verify: Path, ids: list[str]) -> tuple[str, dict]:
    """PostgreSQL 16 in a throw-away container; every example gets its own fresh database."""
    name = f"progverify-sql-{int(time.time())}"
    subprocess.run(["docker", "run", "-d", "--rm", "--name", name, "--network", "none", "-e", "POSTGRES_PASSWORD=x",
                    "-v", f"{verify}:/w:ro", "postgres:16"], check=True, capture_output=True)
    try:
        for _ in range(60):
            if subprocess.run(["docker", "exec", name, "pg_isready", "-U", "postgres"], capture_output=True).returncode == 0:
                break
            time.sleep(1)
        time.sleep(2)
        version = subprocess.run(["docker", "exec", name, "psql", "-U", "postgres", "-tAc", "select version()"],
                                 capture_output=True, text=True).stdout.strip()
        out = {}
        for i, ex in enumerate(ids):
            meta = json.loads((verify / ex / "meta.json").read_text())
            db = f"ex{i}"
            subprocess.run(["docker", "exec", name, "createdb", "-U", "postgres", db], capture_output=True)
            p = subprocess.run(["docker", "exec", name, "psql", "-U", "postgres", "-d", db, "-X", "-q",
                                "-v", "ON_ERROR_STOP=1", "-P", "pager=off", "-f", f"/w/{ex}/{meta['file']}"],
                               capture_output=True, text=True, timeout=TIMEOUT * 2)
            out[ex] = (p.returncode, p.stdout + (p.stderr if p.returncode else ""))
        return version, out
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)


def run_docker(lang: str, verify: Path, ids: list[str]) -> tuple[str, dict]:
    image, vcmd, snippet = RUNNERS[lang]
    lines = ["#!/bin/sh", "set +e", PREP.get(lang, "true"), f'echo "@@VERSION $({vcmd})"']
    for ex in ids:
        meta = json.loads((verify / ex / "meta.json").read_text())
        args = " ".join("'" + a.replace("'", "'\\''") + "'" for a in meta.get("args", []))
        stdin = f"/w/{ex}/stdin.txt" if meta.get("stdin") else "/dev/null"
        if meta.get("stdin"):
            (verify / ex / "stdin.txt").write_text(meta["stdin"], encoding="utf-8", newline="\n")
        body = snippet.format(t=TIMEOUT)
        lines.append(f'echo "@@BEGIN {ex}"; cd /w/{ex}; ID={ex}; F={meta["file"]}; '
                     f'( set -- {args}; {body} ) < {stdin} 2>&1; echo "@@RC $?"')
    script = verify / "run.sh"
    script.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    cmd = ["docker", "run", "--rm", "--network", "none", "--memory", "3g", "-v", f"{verify}:/w", "-w", "/w",
           "-e", "HOME=/tmp", "-e", "DOTNET_CLI_TELEMETRY_OPTOUT=1", "-e", "DOTNET_NOLOGO=1", "-e", "GOFLAGS=-mod=mod",
           "-e", "GOCACHE=/tmp/gocache", image, "sh", "/w/run.sh"]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT * len(ids) + 600)
    out, cur, buf, version = {}, None, [], ""
    for line in p.stdout.splitlines():
        if line.startswith("@@VERSION "):
            version = line[10:].strip()
        elif line.startswith("@@BEGIN "):
            cur, buf = line[8:].strip(), []
        elif line.startswith("@@RC ") and cur:
            out[cur] = (int(line[5:].strip()), "\n".join(buf))
            cur = None
        elif cur:
            buf.append(line)
    if not out:
        raise SystemExit(f"runner produced nothing (rc {p.returncode}): {p.stderr[-2000:]}")
    return version, out


def main() -> None:
    ds = Path(sys.argv[1]).resolve()
    verify = ds / "verify"
    index = json.loads((verify / "index.json").read_text())
    lang = index["ext"]
    ids = [e["id"] for e in index["examples"] if e["runnable"]]
    if "--only" in sys.argv:
        ids = [i for i in ids if i in sys.argv[sys.argv.index("--only") + 1].split(",")]
    started = time.time()
    version, out = run_sql(verify, ids) if lang == "sql" else run_docker(lang, verify, ids)
    results, failed = [], 0
    for ex in ids:
        meta = json.loads((verify / ex / "meta.json").read_text())
        expected = (verify / ex / "expected.txt").read_text(encoding="utf-8")
        rc, actual = out.get(ex, (None, "<<not run>>"))
        (verify / ex / "actual.txt").write_text(actual + "\n", encoding="utf-8", newline="\n")
        if meta.get("expect_fail"):
            ok = rc not in (0, None) and compare(meta["check"], expected, actual)
        else:
            ok = rc == 0 and compare(meta["check"], expected, actual)
        failed += not ok
        results.append({"id": ex, "ok": ok, "rc": rc, "check": meta["check"]})
        if not ok:
            print(f"FAIL {ex} rc={rc}\n--- expected\n{expected}--- actual\n{actual}\n")
    skipped = [e for e in index["examples"] if not e["runnable"]]
    summary = {"course": index["course"], "runtime": version, "image": RUNNERS.get(lang, ("postgres:16",))[0],
               "examined": len(index["examples"]), "run": len(ids), "passed": len(ids) - failed, "failed": failed,
               "not_runnable": [{"id": e["id"], "reason": e["reason"]} for e in skipped],
               "seconds": round(time.time() - started), "results": results,
               "when": time.strftime("%Y-%m-%d %H:%M:%S")}
    if "--only" not in sys.argv:
        (verify / "results.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("results", "not_runnable")}),
          f"not_runnable={len(skipped)}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

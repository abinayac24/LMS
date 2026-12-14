#!/usr/bin/env python3
"""Shared generator for programming-language course datasets (standard library only).

    python datasets/tools/course_gen.py datasets/courses/<key>              # writes <key>/package/ and <key>/verify/
    python datasets/tools/course_gen.py datasets/courses/<key> --build 1.0   # then packs with build_dataset.py

A course is plain data in ``<dataset>/src/content.py`` (``COURSE``; see ``datasets/tools/COURSE_SPEC.md``).
This module only turns that data into the EXISTING ``agnohire-course-package`` 1.0 layout
(``datasets/PACKAGE_STANDARD.md``): text lessons, link resources and downloadable ``.txt`` source files.
It adds no new package format. The importer has no quiz/assignment entity, so quizzes and assignments are
rendered as ordinary text lessons (questions first, answer key at the end), exactly like C-101 / JAV-101.
Nothing here names an institution or a tenant.

Outputs
  package/manifest.json, package/lessons/mNN/*.md, package/files/code/*.txt     (the importable package)
  verify/<id>/  one folder per runnable example: source file(s), expected.txt, meta.json  (NOT packaged;
                consumed by ``programming_verify.py``)
  verify/index.json  every code block with its run status (runnable / not runnable + reason)
  catalog.json  written only if it does not exist yet
"""

import importlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
NON_ALNUM = re.compile(r"[^a-z0-9]+")
MAX_BODY = 400 * 1024
QTYPES = {"mcq", "multi", "truefalse", "short", "output", "fill", "debug"}
QLABEL = {
    "mcq": "Multiple choice (one answer)", "multi": "Multiple choice (several answers)",
    "truefalse": "True or false", "short": "Short answer", "output": "Predict the output",
    "fill": "Fill in the blank", "debug": "Find the bug",
}


def slug(text: str) -> str:
    return NON_ALNUM.sub("-", text.lower()).strip("-")[:48] or "x"


def load(dataset: Path) -> dict:
    sys.path.insert(0, str(dataset / "src"))
    return importlib.import_module("content").COURSE


def fence(lang: str, code: str) -> str:
    code = code.strip("\n")
    ticks = "````" if "```" in code else "```"
    return f"{ticks}{lang}\n{code}\n{ticks}\n"


class Gen:
    def __init__(self, dataset: Path, course: dict):
        self.ds, self.c = dataset, course
        self.pkg, self.verify = dataset / "package", dataset / "verify"
        self.index: list[dict] = []
        self.stats = {"modules": 0, "sections": 0, "lessons": 0, "code_blocks": 0, "runnable": 0,
                      "not_runnable": 0, "links": 0, "quiz_questions": 0, "assignments": 0, "files": 0}

    # ---- code -------------------------------------------------------------------------------------------
    def code_block(self, cid: str, code: dict, collected: list[str], heading: str = "Example") -> str:
        lang = code.get("lang", self.c["fence"])
        out = [f"\n#### {heading}: {code['name']}\n\n"]
        if code.get("file"):
            out.append(f"File: `{code['file']}`\n\n")
        out.append(fence(lang, code["source"]))
        for name, src in code.get("extra_files", {}).items():
            out.append(f"\nSupporting file `{name}`:\n\n" + fence(lang if not name.endswith((".csv", ".txt", ".json")) else "text", src))
        if code.get("stdin"):
            out.append("\nInput used for this run:\n\n" + fence("text", code["stdin"]))
        if code.get("output") is not None:
            out.append("\nExpected output:\n\n" + fence("text", code["output"]))
        if code.get("explain"):
            out.append("\n" + code["explain"].strip("\n") + "\n")
        self.stats["code_blocks"] += 1
        collected.append(f"=== {code['name']} [{cid}] {code.get('file', '')} ===\n{code['source'].strip(chr(10))}\n")
        for name, src in code.get("extra_files", {}).items():
            collected.append(f"=== supporting file {name} [{cid}] ===\n{src.strip(chr(10))}\n")
        entry = {"id": cid, "name": code["name"], "lang": lang}
        if code.get("norun"):
            entry.update(runnable=False, reason=code["norun"])
            self.stats["not_runnable"] += 1
        else:
            if code.get("output") is None:
                raise SystemExit(f"{cid}: runnable example without expected output (set output or norun)")
            fname = code.get("file") or f"main.{self.c['ext']}"
            vdir = self.verify / cid
            vdir.mkdir(parents=True)
            (vdir / fname).write_text(code["source"].strip("\n") + "\n", encoding="utf-8", newline="\n")
            for name, src in code.get("extra_files", {}).items():
                (vdir / name).write_text(src.strip("\n") + "\n", encoding="utf-8", newline="\n")
            (vdir / "expected.txt").write_text(code["output"].strip("\n") + "\n", encoding="utf-8", newline="\n")
            meta = {"file": fname, "stdin": code.get("stdin", ""), "check": code.get("check", "exact"),
                    "args": code.get("args", []), "expect_fail": code.get("expect_fail", False)}
            (vdir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
            entry.update(runnable=True, check=meta["check"])
            self.stats["runnable"] += 1
        self.index.append(entry)
        return "".join(out)

    # ---- quiz / assignment ------------------------------------------------------------------------------
    def quiz(self, qs: list[dict]) -> str:
        if not qs:
            return ""
        lines = ["\n## Questions\n"]
        key = ["\n---\n\n## Answer key\n\nTry every question before reading this part.\n"]
        for i, q in enumerate(qs, 1):
            t = q["type"]
            if t not in QTYPES:
                raise SystemExit(f"unknown question type {t}")
            if "answer" not in q or not q.get("explain"):
                raise SystemExit(f"question without answer/explanation: {q['q'][:60]}")
            lines.append(f"\n**Q{i}.** *({QLABEL[t]})* {q['q'].strip()}\n")
            if q.get("code"):
                lines.append("\n" + fence(q.get("lang", self.c["fence"]), q["code"]))
            if t in ("mcq", "multi"):
                lines.append("\n" + "\n".join(f"- {chr(65 + j)}. {o}" for j, o in enumerate(q["options"])) + "\n")
            elif t == "truefalse":
                lines.append("\n- True\n- False\n")
            ans = q["answer"]
            if t in ("mcq", "multi"):
                idx = ans if isinstance(ans, list) else [ans]
                ans = ", ".join(f"{chr(65 + k)} ({q['options'][k]})" for k in idx)
            elif t == "truefalse":
                ans = "True" if ans else "False"
            key.append(f"\n**Q{i}.** {ans}  \n{q['explain'].strip()}\n")
            self.stats["quiz_questions"] += 1
        return "".join(lines) + "".join(key)

    def assignment(self, a: dict, cid: str, collected: list[str]) -> str:
        self.stats["assignments"] += 1
        out = [f"\n## Assignment: {a['title']}\n\n{a['brief'].strip()}\n"]
        out.append("\n### Requirements\n\n" + "\n".join(f"{i}. {r}" for i, r in enumerate(a["requirements"], 1)) + "\n")
        if a.get("starter"):
            out.append("\n### Starter code\n\n" + fence(self.c["fence"], a["starter"]))
        total = sum(p for _, p in a["rubric"])
        out.append(f"\n### Evaluation criteria ({total} points)\n\n| Criterion | Points |\n|---|---|\n")
        out.append("".join(f"| {c} | {p} |\n" for c, p in a["rubric"]))
        if a.get("hints"):
            out.append("\n### Hints\n\n" + "\n".join(f"- {h}" for h in a["hints"]) + "\n")
        sol = a["solution"]
        out.append("\n---\n\n### Reference solution\n\nAttempt the assignment before reading this solution.\n")
        out.append(self.code_block(cid, sol, collected, heading="Reference solution"))
        return "".join(out)

    # ---- build ------------------------------------------------------------------------------------------
    def run(self) -> dict:
        for d in (self.pkg, self.verify):
            if d.exists():
                shutil.rmtree(d)
        (self.pkg / "lessons").mkdir(parents=True)
        (self.pkg / "files" / "code").mkdir(parents=True)
        self.verify.mkdir(parents=True)
        modules_out, titles = [], set()
        for mi, mod in enumerate(self.c["modules"], 1):
            mkey = f"m{mi:02d}"
            (self.pkg / "lessons" / mkey).mkdir()
            collected: list[str] = []
            sections_out, li = [], 0
            for si, sec in enumerate(mod["sections"], 1):
                lessons_out = []
                for lesson in sec["lessons"]:
                    li += 1
                    lkey = f"{mkey}-l{li:02d}"
                    if lesson["title"].lower() in titles:
                        raise SystemExit(f"duplicate lesson title: {lesson['title']}")
                    titles.add(lesson["title"].lower())
                    parts = [lesson["body"].strip("\n") + "\n"]
                    for ci, code in enumerate(lesson.get("code", []), 1):
                        parts.append(self.code_block(f"{lkey}-c{ci}", code, collected))
                    if lesson.get("after"):
                        parts.append("\n" + lesson["after"].strip("\n") + "\n")
                    parts.append(self.quiz(lesson.get("quiz", [])))
                    if lesson.get("assignment"):
                        parts.append(self.assignment(lesson["assignment"], f"{lkey}-a1", collected))
                    text = "".join(parts)
                    if len(text.encode()) > MAX_BODY:
                        raise SystemExit(f"{lkey}: body larger than 400 KB")
                    fname = f"l{li:02d}-{slug(lesson['title'])}.md"
                    (self.pkg / "lessons" / mkey / fname).write_text(text, encoding="utf-8", newline="\n")
                    resources = []
                    for url, title in lesson.get("links", []):
                        if not url.startswith("https://"):
                            raise SystemExit(f"{lkey}: link must be https: {url}")
                        resources.append({"kind": "link", "url": url, "title": title})
                        self.stats["links"] += 1
                    lessons_out.append({"key": lkey, "title": lesson["title"], "type": "text",
                                        "bodyFile": f"lessons/{mkey}/{fname}",
                                        "durationMinutes": lesson.get("minutes", 20), "resources": resources})
                    self.stats["lessons"] += 1
                sections_out.append({"key": f"{mkey}-s{si}", "title": sec["title"],
                                     "description": sec.get("description", ""), "lessons": lessons_out})
                self.stats["sections"] += 1
            if collected:
                rel = f"files/code/{mkey}-source-code.txt"
                header = (f"{self.c['code']} {self.c['title']} - Module {mi}: {mod['title']}\n"
                          f"Every example of this module. Save each block under the file name shown and run it.\n\n")
                (self.pkg / rel).write_text(header + "\n".join(collected), encoding="utf-8", newline="\n")
                sections_out[-1]["lessons"][-1]["resources"].append(
                    {"kind": "file", "path": rel, "title": f"Module {mi} source code (all examples)", "downloadable": True})
                self.stats["files"] += 1
            modules_out.append({"key": mkey, "title": mod["title"], "description": mod.get("description", ""),
                                "sections": sections_out})
            self.stats["modules"] += 1
        c = self.c
        manifest = {
            "format": "agnohire-course-package", "formatVersion": "1.0",
            "package": {"title": c["title"], "description": c["summary"],
                        "generator": "AgnoHire datasets/tools/course_gen.py", "exportedAt": "2026-12-12T00:00:00Z"},
            "course": {"code": c["code"], "title": c["title"], "summary": c["summary"], "description": c["description"],
                       "learningObjectives": c["objectives"], "duration": c["duration"], "modules": modules_out},
        }
        (self.pkg / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (self.verify / "index.json").write_text(json.dumps({"course": c["code"], "ext": c["ext"], "stats": self.stats,
                                                            "examples": self.index}, indent=1), encoding="utf-8")
        cat = self.ds / "catalog.json"
        if not cat.exists():
            cat.write_text(json.dumps({
                "title": c["title"], "courseCode": c["code"], "subject": c["subject"], "level": "Beginner to Advanced",
                "version": "1.0", "category": "Programming", "domain": "courses", "tags": c["tags"],
                "description": c["summary"], "package": f"{self.ds.name}-agnohire-course-package-v1.0.zip",
            }, indent=2) + "\n", encoding="utf-8")
        return self.stats


def main() -> None:
    ds = Path(sys.argv[1]).resolve()
    stats = Gen(ds, load(ds)).run()
    print(json.dumps(stats))
    if "--build" in sys.argv:
        version = sys.argv[sys.argv.index("--build") + 1]
        subprocess.run([sys.executable, str(TOOLS / "build_dataset.py"), str(ds), "--version", version], check=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generator for the browser-based web courses (HTML-101, CSS-101, BST-101). Standard library only.

    python datasets/tools/web_gen.py datasets/courses/<key> [--work DIR] [--build 1.0]

Same data model and SAME package format as ``course_gen.py`` (it reuses its ``Gen`` for the manifest, lessons,
quizzes, assignments and downloadable source files); only the code examples differ: each one is a complete
page (``file`` + optional ``extra_files``) that is written to ``verify/<id>/`` and checked in a real browser by
``web_verify.mjs``. ``--work DIR`` writes ``package/`` and ``verify/`` under DIR instead of the dataset folder
(parallel authors must not overwrite each other's build). Optional ``COURSE["downloads"]`` attaches extra
reference/starter text files to a lesson. No new package format; HTML files are never packaged (the platform
forbids them): the source is shipped as ``.txt``.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import course_gen as cg

EXT_LANG = {"html": "html", "css": "css", "js": "javascript", "json": "json", "txt": "text", "csv": "text", "svg": "xml"}


def lang_of(name: str) -> str:
    return EXT_LANG.get(name.rsplit(".", 1)[-1].lower(), "text")


class WebGen(cg.Gen):
    def code_block(self, cid, code, collected, heading="Example"):
        if code.get("output") is None:
            raise SystemExit(f"{cid}: example without expected result (output)")
        fname = code.get("file", "index.html")
        out = [f"\n#### {heading}: {code['name']}\n\n", f"File: `{fname}`\n\n", cg.fence(lang_of(fname), code["source"])]
        for name, src in code.get("extra_files", {}).items():
            out.append(f"\nFile: `{name}`\n\n" + cg.fence(lang_of(name), src))
        out.append("\nExpected result in the browser:\n\n" + code["output"].strip("\n") + "\n")
        if code.get("explain"):
            out.append("\n" + code["explain"].strip("\n") + "\n")
        self.stats["code_blocks"] += 1
        collected.append(f"=== {code['name']} [{cid}] {fname} ===\n{code['source'].strip(chr(10))}\n")
        for name, src in code.get("extra_files", {}).items():
            collected.append(f"=== {name} [{cid}] ===\n{src.strip(chr(10))}\n")
        vdir = self.verify / cid
        vdir.mkdir(parents=True)
        files = {fname: code["source"], **code.get("extra_files", {})}
        for n, s in files.items():
            p = vdir / n
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(s.strip("\n") + "\n", encoding="utf-8", newline="\n")
        for a in code.get("assets", []):  # small original media files shipped with the tools (see make_web_assets.mjs)
            shutil.copyfile(Path(__file__).parent / "web_assets" / a, vdir / a)
        meta = {"file": fname, "expect": code.get("expect", []), "also": code.get("also", []),
                "responsive": code.get("responsive", False), "expect_fail": code.get("expect_fail", False)}
        (vdir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        self.index.append({"id": cid, "name": code["name"], "lang": "html", "runnable": True, "file": fname,
                           "assertions": len(meta["expect"])})
        self.stats["runnable"] += 1
        return "".join(out)


def add_downloads(pkg: Path, course: dict, stats: dict) -> None:
    items = course.get("downloads", [])
    if not items or len(course["modules"]) != 12:  # partial authoring builds (WEB_MODULES) skip downloads
        return
    man_p = pkg / "manifest.json"
    man = json.loads(man_p.read_text(encoding="utf-8"))
    mods = man["course"]["modules"]
    for d in items:
        rel = d["path"]
        p = pkg / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if d.get("asset"):
            shutil.copyfile(Path(__file__).parent / "web_assets" / d["asset"], p)
        else:
            p.write_text(d["text"].strip("\n") + "\n", encoding="utf-8", newline="\n")
        lessons = [ls for sec in mods[d["module"] - 1]["sections"] for ls in sec["lessons"]]
        lessons[d.get("lesson", -1)]["resources"].append(
            {"kind": "file", "path": rel, "title": d["title"], "downloadable": True})
        stats["files"] += 1
    man_p.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    ds = Path(sys.argv[1]).resolve()
    course = cg.load(ds)
    g = WebGen(ds, course)
    if "--work" in sys.argv:
        work = Path(sys.argv[sys.argv.index("--work") + 1]).resolve()
        g.pkg, g.verify = work / "package", work / "verify"
    # the catalogue file is written by hand for these courses; never let the shared generator create one
    stats = g.run()
    add_downloads(g.pkg, course, stats)
    (g.verify / "index.json").write_text(json.dumps({"course": course["code"], "ext": "html", "stats": stats,
                                                     "examples": g.index}, indent=1), encoding="utf-8")
    print(json.dumps(stats))
    if "--build" in sys.argv:
        version = sys.argv[sys.argv.index("--build") + 1]
        subprocess.run([sys.executable, str(cg.TOOLS / "build_dataset.py"), str(ds), "--version", version], check=True)


if __name__ == "__main__":
    main()

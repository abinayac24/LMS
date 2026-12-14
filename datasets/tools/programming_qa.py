#!/usr/bin/env python3
"""Content and resource QA for a generated programming course package (standard library only).

    python datasets/tools/programming_qa.py datasets/courses/<key> [--no-links]

Checks the generated ``package/`` (not the source): lesson depth, duplicated paragraphs inside the course,
every module has a quiz (with answer key) and an assignment (rubric + reference solution), capstone and final
assessment present, resources referenced by the manifest exist, and every external link answers (documentation:
HTTP status via GET; YouTube: the oEmbed endpoint must return a title + channel). Writes ``<dataset>/qa.json``.
"""

import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (AgnoHire dataset link check)"}
YT = re.compile(r"^https://(www\.)?youtube\.com/watch\?v=([\w-]{11})$")


def words(md: str) -> int:
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    return len(re.findall(r"[A-Za-z0-9']+", md))


def check_link(url: str) -> dict:
    m = YT.match(url)
    try:
        if m:
            q = urllib.parse.quote(url, safe="")
            with urllib.request.urlopen(urllib.request.Request(
                    f"https://www.youtube.com/oembed?url={q}&format=json", headers=UA), timeout=25) as r:
                d = json.loads(r.read())
            return {"url": url, "ok": True, "status": 200, "oembedTitle": d.get("title"), "channel": d.get("author_name")}
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=25) as r:
            return {"url": url, "ok": r.status == 200, "status": r.status}
    except urllib.error.HTTPError as e:
        return {"url": url, "ok": False, "status": e.code}
    except Exception as e:  # noqa: BLE001
        return {"url": url, "ok": False, "status": f"error: {type(e).__name__}: {e}"[:160]}


def main() -> None:
    ds = Path(sys.argv[1]).resolve()
    pkg = ds / "package"
    man = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    problems, lessons, paras = [], [], {}
    links: dict[str, list[str]] = {}
    for m in man["course"]["modules"]:
        has_quiz = has_assign = False
        for s in m["sections"]:
            for lesson in s["lessons"]:
                body = (pkg / lesson["bodyFile"]).read_text(encoding="utf-8")
                w = words(body)
                lessons.append({"key": lesson["key"], "title": lesson["title"], "words": w,
                                "codeBlocks": body.count("#### Example:") + body.count("#### Reference solution:")})
                if "## Learning objectives" not in body:
                    problems.append(f"{lesson['key']}: no learning objectives")
                if w < 300:
                    problems.append(f"{lesson['key']}: only {w} words")
                if "## Answer key" in body:
                    has_quiz = True
                if "## Assignment:" in body and "### Evaluation criteria" in body and "### Reference solution" in body:
                    has_assign = True
                for p in re.split(r"\n\s*\n", re.sub(r"```.*?```", "", body, flags=re.S)):
                    p = " ".join(p.split())
                    if len(p) >= 160:
                        paras.setdefault(hashlib.sha1(p.encode()).hexdigest(), []).append(lesson["key"])
                for r in lesson.get("resources", []):
                    if r["kind"] == "link":
                        links.setdefault(r["url"], []).append(lesson["key"])
                    elif not (pkg / r["path"]).is_file():
                        problems.append(f"{lesson['key']}: missing file {r['path']}")
        if not has_quiz:
            problems.append(f"{m['key']} {m['title']}: no quiz with answer key")
        if not has_assign:
            problems.append(f"{m['key']} {m['title']}: no assignment with rubric and reference solution")
    dups = {h: ks for h, ks in paras.items() if len(ks) > 1}
    for ks in dups.values():
        problems.append(f"duplicated paragraph in {', '.join(sorted(set(ks)))}")
    titles = " ".join(lsn["title"].lower() for lsn in lessons)
    if "capstone" not in titles:
        problems.append("no capstone lesson")
    if "final assessment" not in titles and "final exam" not in titles:
        problems.append("no final assessment lesson")
    results = []
    if "--no-links" not in sys.argv:
        with ThreadPoolExecutor(8) as ex:
            results = list(ex.map(check_link, sorted(links)))
        for r in results:
            r["lessons"] = links[r["url"]]
            if not r["ok"]:
                problems.append(f"link {r['url']} -> {r['status']}")
    ws = [lsn["words"] for lsn in lessons]
    out = {"course": man["course"]["code"], "lessons": len(lessons), "words": sum(ws),
           "minWords": min(ws), "medianWords": sorted(ws)[len(ws) // 2],
           "videos": sum(1 for u in links if YT.match(u)), "docLinks": sum(1 for u in links if not YT.match(u)),
           "links": results, "problems": problems, "lessonStats": lessons}
    (ds / "qa.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("links", "lessonStats", "problems")}),
          f"problems={len(problems)}")
    for p in problems[:40]:
        print("  -", p)


if __name__ == "__main__":
    main()

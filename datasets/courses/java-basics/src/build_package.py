#!/usr/bin/env python3
"""Generates ``../package/`` (manifest, lessons, images, code-example files) for Java Basics.

    python datasets/courses/java-basics/src/build_package.py

Standard library only. The course text lives in ``content_*.py`` (one dict per module); this file
turns it into the standard ``agnohire-course-package`` layout (see ``datasets/PACKAGE_STANDARD.md``)
and never writes outside ``../package/``. Packing into the ZIP is a separate step
(``datasets/tools/build_dataset.py``). Nothing here names an institution or a tenant.
"""

import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = HERE.parent
PKG = DATASET / "package"
sys.path.insert(0, str(HERE))

import diagrams  # noqa: E402
from content_a import MODULES as A  # noqa: E402
from content_b import MODULES as B  # noqa: E402
from content_c import MODULES as C  # noqa: E402
from content_d import MODULES as D  # noqa: E402
from content_e import MODULES as E  # noqa: E402
from content_f import MODULES as F  # noqa: E402

MODULES = sorted([*A, *B, *C, *D, *E, *F], key=lambda m: m["n"])
IMG = re.compile(r"\(\.\./\.\./files/img/([a-z0-9-]+\.png)\)")
JAVA_BLOCK = re.compile(r"```java\n(.*?)```", re.S)
DOCS = [
    {"kind": "link", "url": "https://dev.java/learn/", "title": "Dev.java: learn Java (official)"},
    {"kind": "link", "url": "https://docs.oracle.com/en/java/javase/21/docs/api/", "title": "Java SE 21 API documentation"},
]
def _yt(vid: str, title: str) -> dict:
    return {"kind": "link", "url": f"https://www.youtube.com/watch?v={vid}", "title": title}


# External videos only (never bundled or downloaded). Every id was found on the publisher's own page or in
# YouTube search results and confirmed through YouTube's oEmbed endpoint (title + channel) before use.
# Keyed by lesson key. Lessons not listed have no verified video and are intentionally left without one.
FCC_MATT = ("7WiJGTPuVeU", "Video: Java Beginner Course, JDK, JVM, javac and installation (freeCodeCamp.org, Matt Speake)")
FCC_FARHAN = ("A74TOX803D0", "Video: Java Programming for Beginners, full course (freeCodeCamp.org, Farhan Hasin Chowdhury)")
FCC_TIM = ("GoXwIVyNvX0", "Video: Intro to Java Programming, course for absolute beginners (freeCodeCamp.org, Tim Ruscica)")
VIDEOS: dict[str, list[tuple[str, str]]] = {
    "m01-l01": [FCC_MATT],
    "m01-l02": [FCC_MATT],
    "m02-l01": [FCC_MATT],
    "m03-l01": [FCC_FARHAN, FCC_TIM],
    "m04-l01": [FCC_TIM],
    "m05-l01": [FCC_FARHAN, FCC_TIM],
    "m06-l01": [FCC_FARHAN, FCC_TIM],
    "m07-l01": [FCC_FARHAN],
    "m09-l01": [("DYbi93vuSaU", "Video: Learn Java object-oriented programming in 10 minutes (Bro Code)"),
                ("Znmz_WxMxp4", "Video: Class and object theory in Java (Telusko)")],
    "m11-l01": [("GTP5lVEKXaU", "Video: Learn Java inheritance in 9 minutes (Bro Code)"),
                ("6U-0aUBiO5A", "Video: Polymorphism in Java (Telusko)")],
    "m12-l01": [("HvPlEJ3LHgE", "Video: Abstract classes and methods in Java explained in 7 minutes (Coding with John)"),
                ("A1uqgEz3hB0", "Video: What is an interface in Java (Telusko)")],
    "m13-l01": [("1XAfapkBQjk", "Video: Exception handling in Java tutorial (Coding with John)")],
    "m14-l01": [("BqQ0qR8kmw8", "Video: ArrayList in Java (Telusko)"),
                ("XLbvmMz8Fr8", "Video: Introduction to HashMap in Java (Kunal Kushwaha)")],
    "m17-l02": [("49bIIa6id08", "Video: Code a simple banking program with Java, a similar console project built end to end (Bro Code)")],
}

SECTION_NAMES = {
    "default": (
        ("Core concepts", "The ideas of the module, each with runnable examples and expected output."),
        ("Hands-on practice", "Exercises to type, run and extend, with worked solutions."),
        ("Knowledge check", "Questions to test your understanding, with an answer key."),
    ),
}


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip("\n") + "\n", encoding="utf-8", newline="\n")


def lesson_entry(key: str, slug: str, lesson: dict, extra_resources: list[dict]) -> dict:
    body = lesson["body"]
    entry: dict = {
        "key": key,
        "title": lesson["title"],
        "type": "text",
        "bodyFile": f"lessons/{key.split('-')[0]}/{slug}.md",
        "durationMinutes": lesson["minutes"],
    }
    resources: list[dict] = []
    for name in dict.fromkeys(IMG.findall(body)):
        resources.append({"kind": "file", "path": f"files/img/{name}", "title": f"Diagram: {name[:-4].replace('-', ' ')}"})
    resources.extend(extra_resources)
    if resources:
        entry["resources"] = resources
    return entry


def build() -> None:
    if PKG.exists():
        shutil.rmtree(PKG)
    PKG.mkdir(parents=True)
    used_images = diagrams.build_all(PKG / "files" / "img")

    modules_out: list[dict] = []
    total_minutes = 0
    for m in MODULES:
        n = m["n"]
        mkey = f"m{n:02d}"
        names = m.get("sections") or SECTION_NAMES["default"]
        groups = [m["learn"], [m["practice"]], [m["check"]]]
        examples: list[str] = []
        for lesson in m["learn"]:
            examples.extend(JAVA_BLOCK.findall(lesson["body"]))
        code_path = None
        if examples:
            code_path = f"files/code/{mkey}-code-examples.txt"
            header = f"Java Basics, module {n}: {m['title']}\nCode examples from the lessons, collected for copy and paste.\n"
            parts = [f"// ---- Example {i} ----\n{code.strip()}\n" for i, code in enumerate(examples, 1)]
            write(PKG / code_path, header + "\n" + "\n".join(parts))

        sections: list[dict] = []
        counter = 0
        for (sec_title, sec_desc), lessons in zip(names, groups):
            items: list[dict] = []
            for lesson in lessons:
                counter += 1
                key = f"{mkey}-l{counter:02d}"
                slug = f"l{counter:02d}-" + re.sub(r"[^a-z0-9]+", "-", lesson["title"].lower()).strip("-")[:48].rstrip("-")
                write(PKG / "lessons" / mkey / f"{slug}.md", lesson["body"])
                extra: list[dict] = []
                if counter == 1:
                    extra.extend(DOCS)
                if lesson is m["practice"] and code_path:
                    extra.append({"kind": "file", "path": code_path, "title": f"Module {n} code examples (text)", "downloadable": True})
                extra.extend(_yt(v, t) for v, t in VIDEOS.get(key, []))
                items.append(lesson_entry(key, slug, lesson, extra))
                total_minutes += lesson["minutes"]
            sections.append({"key": f"{mkey}-s{len(sections) + 1}", "title": sec_title, "description": sec_desc, "lessons": items})
        modules_out.append({"key": mkey, "title": f"{n}. {m['title']}", "description": m["description"], "sections": sections})

    hours = round(total_minutes / 60)
    manifest = {
        "format": "agnohire-course-package",
        "formatVersion": "1.0",
        "package": {
            "title": "Java Basics",
            "description": "A beginner course covering core Java: syntax, control flow, methods, object-oriented programming, exceptions, collections and files, ending in a practical project.",
            "generator": "agnohire-dataset-builder 1.0 (java-basics)",
            "exportedAt": "2026-12-04T00:00:00Z",
        },
        "course": {
            "code": "JAV-101",
            "title": "Java Basics",
            "summary": "A complete beginner course in Java. Seventeen modules take you from installing the JDK and your first program to classes, inheritance, interfaces, exceptions, collections and files, with worked examples, exercises with solutions, a knowledge check in every module and a final project.",
            "description": (
                "Java Basics teaches programming with Java from the ground up. No previous programming experience is needed. "
                "Every module follows the same rhythm: short explanations with complete, runnable examples and their expected output, "
                "hands-on exercises with worked solutions, and a knowledge check with an answer key.\n\n"
                "You will install the JDK and write your first program, then learn variables, data types, operators, decisions and loops. "
                "You will group data in arrays and strings, organise code into methods, and model real things with classes and objects, "
                "constructors and encapsulation, inheritance and polymorphism, abstraction and interfaces. You will handle errors with exceptions, "
                "store data in the collections framework, and read and write files. A module of problem-solving exercises and a final practical "
                "project, a console grade tracker, bring everything together.\n\n"
                "Everything in the course was written for this course. Code examples target Java 17 or newer (Java 21 is recommended) and use "
                "only the standard library, so a plain JDK and any text editor are enough."
            ),
            "learningObjectives": [
                "Explain what the JDK, JRE and JVM are and compile and run a Java program",
                "Use variables, primitive types, operators, conditions and loops to write working programs",
                "Work with arrays, strings and methods to organise and reuse code",
                "Model real-world things with classes, objects, constructors and encapsulation",
                "Apply inheritance, polymorphism, abstract classes and interfaces",
                "Handle errors safely with exceptions and try/catch/finally",
                "Store and process data with ArrayList, HashSet, HashMap and other collections",
                "Read and write text files with java.nio.file",
                "Break a problem into steps and solve it with a tested Java program",
                "Build and extend a complete console application from a written brief",
            ],
            "duration": f"About {hours} hours",
            "modules": modules_out,
        },
    }
    write(PKG / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"modules={len(modules_out)} lessons={sum(len(s['lessons']) for mo in modules_out for s in mo['sections'])} images={len(used_images)} minutes={total_minutes}")


if __name__ == "__main__":
    build()

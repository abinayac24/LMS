#!/usr/bin/env python3
"""Generates ``../package/`` (manifest, lessons, images, code-example files) for C Programming (C-101).

    python datasets/courses/c-programming/src/build_package.py

Standard library only. The course text lives in ``content_*.py`` (one dict per module); this file
turns it into the standard ``agnohire-course-package`` layout (see ``datasets/PACKAGE_STANDARD.md``)
and never writes outside ``../package/``. Packing into the ZIP is a separate step
(``datasets/tools/build_dataset.py``). Nothing here names an institution or a tenant.

Same structure and conventions as the Java Basics (JAV-101) generator; the only differences are the
course metadata, the language of the collected code blocks and the resource lists.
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

MODULES = sorted([*A, *B, *C, *D], key=lambda m: m["n"])
IMG = re.compile(r"\(\.\./\.\./files/img/([a-z0-9-]+\.png)\)")
C_BLOCK = re.compile(r"```c\n(.*?)```", re.S)


def is_program(code: str) -> bool:
    """A complete program (has main) or a named file of a multi-file example (first line '/* file: x */')."""
    return "int main" in code or code.lstrip().startswith("/* file:")


def link(url: str, title: str) -> dict:
    return {"kind": "link", "url": url, "title": title}


def video(vid: str, title: str) -> dict:
    return link(f"https://www.youtube.com/watch?v={vid}", title)


# Trusted reference links (all https, all checked to answer HTTP 200), keyed by module number and attached to
# the first lesson of that module.
REFERENCES: dict[int, list[dict]] = {
    1: [
        link("https://en.cppreference.com/w/c", "C reference (cppreference.com)"),
        link("https://www.open-std.org/jtc1/sc22/wg14/", "ISO/IEC JTC1/SC22/WG14: the C standardisation working group"),
    ],
    2: [
        link("https://gcc.gnu.org/onlinedocs/", "GCC online documentation"),
        link("https://www.msys2.org/", "MSYS2: GCC toolchain for Windows"),
        link("https://code.visualstudio.com/docs/languages/cpp", "Visual Studio Code: C/C++ support"),
    ],
    6: [link("https://en.cppreference.com/w/c/io", "C reference: input/output library")],
    11: [link("https://en.cppreference.com/w/c/string/byte", "C reference: null-terminated byte strings")],
    14: [
        link("https://en.cppreference.com/w/c/memory", "C reference: dynamic memory management"),
        link("https://man7.org/linux/man-pages/man3/malloc.3.html", "Linux man page: malloc, free, calloc, realloc"),
    ],
    15: [link("https://man7.org/linux/man-pages/man3/fopen.3.html", "Linux man page: fopen")],
    16: [link("https://en.cppreference.com/w/c/preprocessor", "C reference: preprocessor")],
    17: [
        link("https://sourceware.org/gdb/documentation/", "GDB documentation"),
        link("https://valgrind.org/docs/manual/quick-start.html", "Valgrind quick start guide"),
        link("https://clang.llvm.org/docs/AddressSanitizer.html", "AddressSanitizer documentation"),
    ],
}

# External videos only (never bundled or downloaded). Every id was found through YouTube search results or the
# publisher's own article and confirmed through YouTube's oEmbed endpoint (title + channel) before use.
# Keyed by lesson key. Lessons not listed have no verified video and are intentionally left without one.
FCC_C = ("KJgsSFOSQv0", "Video: C Programming Tutorial for Beginners, full course (freeCodeCamp.org)")
BRO_C = ("87SH2Cn0s9A", "Video: C Programming Full Course for free (Bro Code)")
VIDEOS: dict[str, list[tuple[str, str]]] = {
    "m01-l01": [FCC_C],
    "m01-l02": [BRO_C],
    "m02-l01": [("gq_ZXCuRhU4", "Video: How to set up a C programming environment on Windows (Portfolio Courses)"),
                ("RCsfDcvREzU", "Video: How to set up a C programming environment on a Mac (Portfolio Courses)")],
    "m03-l02": [("cwtpLIWylAw", "Video: CS50x 2024, Lecture 1: C, compiling and running programs (CS50)")],
    "m04-l02": [("Fc9htmvVZ9U", "Video: Data types (CS50 Shorts)")],
    "m05-l01": [("f1xZf4iJDWE", "Video: Operators (CS50 Shorts)")],
    "m10-l01": [("YdSycMcxvY0", "Video: Arrays (CS50 Shorts)")],
    "m12-l01": [("XISnO2YhnsY", "Video: Pointers (CS50 Shorts)"),
                ("2GDiXG5RfNE", "Video: Introduction to pointers (Portfolio Courses)"),
                ("MIL2BK02X8A", "Video: Pointers in C for absolute beginners, full course (freeCodeCamp.org)")],
    "m13-l01": [("E4lb2gkyXr8", "Video: Structures (CS50 Shorts)"),
                ("e9OXqEPF-5M", "Video: Structs in C are easy (Bro Code)")],
    "m14-l01": [("9uhSYDY4sxA", "Video: Dynamic memory allocation (CS50)")],
    "m14-l02": [("SCkynYVIkRU", "Video: Dynamic memory allocation in C (Intellipaat)")],
    "m15-l01": [("HQNsriyMhtY", "Video: File access basics (Portfolio Courses)")],
    "m17-l01": [("G4OIp_5fF1A", "Video: GDB (CS50 Shorts)"),
                ("VtkMZjvvKaU", "Video: Debugging (CS50 Shorts)")],
}

SECTION_NAMES = (
    ("Core concepts", "The ideas of the module, each with complete programs and expected output."),
    ("Hands-on practice", "Exercises to type, compile and extend, with worked solutions."),
    ("Knowledge check", "Questions to test your understanding, with an answer key."),
)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip("\n") + "\n", encoding="utf-8", newline="\n")


def lesson_entry(key: str, slug: str, lesson: dict, extra_resources: list[dict]) -> dict:
    entry: dict = {
        "key": key,
        "title": lesson["title"],
        "type": "text",
        "bodyFile": f"lessons/{key.split('-')[0]}/{slug}.md",
        "durationMinutes": lesson["minutes"],
    }
    resources: list[dict] = []
    for name in dict.fromkeys(IMG.findall(lesson["body"])):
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
        names = m.get("sections") or SECTION_NAMES
        groups = [m["learn"], [m["practice"]], [m["check"]]]
        examples: list[str] = []
        for lesson in m["learn"]:
            examples.extend(code for code in C_BLOCK.findall(lesson["body"]) if is_program(code))
        code_path = None
        if examples:
            code_path = f"files/code/{mkey}-code-examples.txt"
            header = (
                f"C Programming (C-101), module {n}: {m['title']}\n"
                "Complete programs from the lessons, collected for copy and paste.\n"
                "Save each example in its own file ending in .c (for a multi-file example use the file name in its first-line comment),\n"
                "then compile, for example:  gcc -std=c17 -Wall -Wextra -o example example.c\n"
            )
            parts = [f"/* ---- Example {i} ---- */\n{code.strip()}\n" for i, code in enumerate(examples, 1)]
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
                    extra.extend(REFERENCES.get(n, []))
                if lesson is m["practice"] and code_path:
                    extra.append({"kind": "file", "path": code_path, "title": f"Module {n} code examples (text)", "downloadable": True})
                extra.extend(video(v, t) for v, t in VIDEOS.get(key, []))
                items.append(lesson_entry(key, slug, lesson, extra))
                total_minutes += lesson["minutes"]
            sections.append({"key": f"{mkey}-s{len(sections) + 1}", "title": sec_title, "description": sec_desc, "lessons": items})
        modules_out.append({"key": mkey, "title": f"{n}. {m['title']}", "description": m["description"], "sections": sections})

    hours = round(total_minutes / 60)
    manifest = {
        "format": "agnohire-course-package",
        "formatVersion": "1.0",
        "package": {
            "title": "C Programming",
            "description": "A beginner course covering core C: syntax, control flow, functions, arrays, strings, pointers, structures, dynamic memory and files, ending in a practical project.",
            "generator": "agnohire-dataset-builder 1.0 (c-programming)",
            "exportedAt": "2026-12-04T00:00:00Z",
        },
        "course": {
            "code": "C-101",
            "title": "C Programming",
            "summary": "A complete beginner course in C. Seventeen modules take you from installing a compiler and your first program to pointers, structures, dynamic memory and files, with complete worked examples, exercises with solutions, a knowledge check in every module, a debugging module and a final project.",
            "description": (
                "C Programming teaches programming with C from the ground up. No previous programming experience is needed. "
                "Every module follows the same rhythm: short explanations with complete, compilable examples and their expected output, "
                "hands-on exercises with worked solutions, and a knowledge check with an answer key.\n\n"
                "You will install a compiler and write your first program, learn how source code becomes an executable, then study variables, data types, "
                "operators, input and output, decisions and loops. You will organise code into functions, store data in arrays and strings, and then meet the "
                "features that make C distinctive: pointers, structures and unions, and dynamic memory allocation. You will read and write files, split a program "
                "into header and source files, and learn to find bugs with warnings, assertions, a debugger and sanitizers. A final practical project, a contact book, "
                "brings everything together.\n\n"
                "C gives you direct control of memory, and the course teaches the safe habits that go with it: bounded input and string handling, checked allocations, "
                "one owner for every block of memory, and tools that find buffer overflows, invalid memory access and leaks. "
                "Everything in the course was written for this course. Examples target the C17 standard and use only the standard library, "
                "so GCC or Clang and any text editor are enough."
            ),
            "learningObjectives": [
                "Explain how a C program is preprocessed, compiled, linked and run, and build one with GCC or Clang",
                "Use variables, data types, operators, conditions and loops to write working programs",
                "Read input and format output safely with printf, scanf and fgets",
                "Organise code into functions, including recursion, and into header and source files",
                "Work with arrays and null-terminated strings without overflowing a buffer",
                "Use pointers and pointer arithmetic, and pass data to functions by address",
                "Model data with structures, unions, enumerations and typedef",
                "Allocate, resize and free heap memory, and recognise leaks, dangling pointers and invalid access",
                "Read and write text and binary files with error checking",
                "Debug with warnings, assertions, gdb and sanitizers, and build and extend a complete console application",
            ],
            "duration": f"About {hours} hours",
            "modules": modules_out,
        },
    }
    write(PKG / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
    lessons_total = sum(len(s["lessons"]) for mo in modules_out for s in mo["sections"])
    print(f"modules={len(modules_out)} lessons={lessons_total} images={len(used_images)} minutes={total_minutes}")


if __name__ == "__main__":
    build()

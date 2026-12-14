# Programming course content spec (`src/content.py`)

Used by `datasets/tools/course_gen.py` for the programming-language datasets under `datasets/courses/<key>/`.
It produces the existing `agnohire-course-package` 1.0 layout. There is no new format.

```python
COURSE = {
    "code": "CPP-101", "title": "C++ Programming", "subject": "C++",
    "fence": "cpp",            # Markdown fence language for examples
    "ext": "cpp",              # runner key: cpp js sql cs php go rs kt swift R
    "tags": ["programming", "c++", ...],
    "summary": "one paragraph (catalogue + package description)",
    "description": "Markdown: overview, prerequisites, installation, how the course is organised",
    "objectives": ["...", ...],          # course learning objectives
    "duration": "60 hours",
    "modules": [MODULE, ...],
}
MODULE  = {"title": str, "description": str, "sections": [SECTION, ...]}
SECTION = {"title": str, "description": str, "lessons": [LESSON, ...]}
LESSON  = {
    "title": str,                        # unique in the course
    "minutes": int,
    "body": "Markdown, starting with '## Learning objectives'. Do not repeat the title as an H1.",
    "code": [CODE, ...],                 # optional; rendered after the body under '#### Example: <name>'
    "after": "Markdown placed after the examples (exercises, common mistakes ...)",   # optional
    "quiz": [QUESTION, ...],             # optional; rendered as Questions + Answer key
    "assignment": ASSIGNMENT,            # optional
    "links": [("https://...", "Title (Publisher)"), ...],   # VERIFIED https links only
}
CODE = {
    "name": "Readable example name",
    "source": "complete, compilable program",
    "output": "exact expected stdout (stderr is merged)",    # required unless norun
    "file": "main.cpp",                  # optional (default main.<ext>)
    "stdin": "...", "args": [...],        # optional
    "check": "exact" | "lines" | "none",  # default exact; 'lines' for e.g. timing-dependent output
    "expect_fail": False,                 # True = demonstrates a compile/runtime error (must exit non-zero)
    "extra_files": {"data.csv": "..."},   # optional supporting files (same folder)
    "norun": "reason",                    # ONLY when it cannot run in a Linux container (e.g. SwiftUI, browser DOM)
    "explain": "Markdown after the expected output (line-by-line explanation)",
}
QUESTION = {"type": "mcq|multi|truefalse|short|output|fill|debug", "q": str, "code": optional str,
            "options": [...] (mcq/multi), "answer": index | [indices] | bool | str, "explain": str}
ASSIGNMENT = {"title", "brief", "requirements": [...], "starter": optional code,
              "rubric": [("criterion", points), ...], "hints": [...], "solution": CODE}
```

Rules: real code only, no pseudocode. Every runnable example is compiled and executed by
`programming_verify.py` and must produce exactly `output`. Links must come from the verified list. Never invent a URL.

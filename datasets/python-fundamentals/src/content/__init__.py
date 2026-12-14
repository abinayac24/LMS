"""Course-level metadata and the ordered list of module sources."""

from content.m01 import MODULE as M01
from content.m02 import MODULE as M02
from content.m03 import MODULE as M03
from content.m04 import MODULE as M04
from content.m05 import MODULE as M05
from content.m06 import MODULE as M06
from content.m07 import MODULE as M07
from content.m08 import MODULE as M08
from content.m09 import MODULE as M09
from content.m10 import MODULE as M10

MODULES = [M01, M02, M03, M04, M05, M06, M07, M08, M09, M10]

COURSE = {
    "package": {
        "title": "Python Fundamentals",
        "description": "A beginner course covering core Python 3: syntax, data types, control "
        "flow, functions, collections, object-oriented programming, exceptions and files.",
        "generator": "agnohire-python-fundamentals-builder 1.0",
        "exportedAt": "2026-12-01T00:00:00Z",
    },
    "code": "PYF-101",
    "title": "Python Fundamentals",
    "summary": "A complete beginner course in Python 3. Ten modules take you from your first "
    "program to classes, exceptions and file handling, with worked examples, exercises with "
    "solutions and a knowledge check in every module.",
    "description": "Python Fundamentals teaches programming from the ground up using Python 3. "
    "No previous programming experience is needed. Each of the ten modules has the same "
    "rhythm: short explanations with runnable examples, a set of hands-on exercises with worked "
    "solutions, a knowledge check with an answer key, and a quick-reference sheet you can print.\n\n"
    "You will start by installing Python and running your first program, then learn variables "
    "and data types, operators and expressions, conditional statements, loops and functions. "
    "You will store data in lists, tuples and dictionaries, model real things with classes, "
    "handle errors gracefully with exceptions and read and write files.\n\n"
    "Everything in the course was written for this course. Code examples target Python 3.10 or "
    "newer (the match statement in Module 4 needs 3.10). All examples can be run unchanged.",
    "learningObjectives": [
        "Install Python, run programs and use the interactive interpreter",
        "Use variables and the core data types: numbers, strings and booleans",
        "Write expressions with arithmetic, comparison and logical operators",
        "Make decisions in code with if, elif, else and match",
        "Repeat work with while and for loops, range, break and continue",
        "Write reusable functions with parameters, return values and sensible scope",
        "Store and process data with lists, tuples, sets and dictionaries",
        "Model real-world things with classes, inheritance and special methods",
        "Handle errors safely with try, except, else, finally and custom exceptions",
        "Read, write and organise data in text, CSV and JSON files",
    ],
    "duration": "About 26 hours",
}

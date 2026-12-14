import importlib

_MODULES = []
for _i in range(1, 19):
    try:
        _MODULES.append(importlib.import_module(f"m{_i:02d}").MODULE)
    except ModuleNotFoundError as exc:
        if exc.name != f"m{_i:02d}":
            raise
        break

COURSE = {
    "code": "JS-101",
    "title": "JavaScript Programming",
    "subject": "JavaScript",
    "fence": "js",
    "ext": "js",
    "tags": ["programming", "javascript", "node.js", "web development", "es6", "async", "dom", "rest api", "testing"],
    "summary": (
        "A complete, practical JavaScript course from first program to a tested capstone project: variables, types, "
        "control flow, functions, arrays, objects, strings and regular expressions, modern ES2015+ syntax, modules, "
        "closures, prototypes and classes, error handling and debugging, asynchronous code with promises and "
        "async/await, the browser DOM, events and local storage, Node.js, HTTP and REST APIs with fetch, and testing "
        "with node:test. Every runnable example is shown with its exact output."
    ),
    "description": r"""
## About this course

JavaScript Programming (JS-101) teaches modern JavaScript as it is written today, in the browser and in Node.js.
It starts from zero and ends with a multi-part capstone project and a final assessment. Every concept is shown in
complete programs that you can run, each with the exact output it prints.

## Prerequisites

- Comfortable using a computer, files and folders, and a terminal (every command is shown).
- No previous programming experience is required. Basic HTML helps for the browser module, which explains what it uses.

## Installation

Module 1 walks through installing **Node.js LTS** (22 or newer) from nodejs.org, **Visual Studio Code** from
code.visualstudio.com and using your browser's **developer tools**, on Windows, macOS and Linux. No other software
or package is needed: all examples use only the language and Node.js built-in modules.

## How the course is organised

18 modules progress from Beginner (setup, variables, control flow, functions, arrays, objects) through Intermediate
(strings and regular expressions, modern syntax and modules, closures, `this`, prototypes, classes) and Advanced
(errors and debugging, asynchronous JavaScript) to Practical work (DOM and events, Node.js, HTTP and REST, testing)
and Industry readiness (capstone project, final assessment).

Each module has three sections: **Concepts** (explanations and runnable examples), **Practice** (graded exercises,
a debugging exercise and a real-world scenario, with solutions) and **Assessment** (a quiz with answer key and an
assignment with a 100-point rubric and a reference solution). Each module also offers a downloadable text file with
all of its example source code.
""",
    "objectives": [
        "Install and use Node.js, VS Code and browser developer tools to write, run and debug JavaScript.",
        "Use variables, data types, operators, conditionals and loops correctly, including type coercion rules.",
        "Write functions, including arrow functions, default and rest parameters, and explain scope and closures.",
        "Process data with arrays, objects, Map, Set, strings, JSON and regular expressions.",
        "Apply modern ES2015+ features: destructuring, spread and rest, modules, optional chaining and classes.",
        "Explain prototypes and the value of `this`, and design programs with classes and composition.",
        "Handle errors with try/catch and custom errors, and debug programs systematically.",
        "Write asynchronous code with callbacks, promises and async/await, and explain the event loop.",
        "Manipulate the browser DOM, handle events and persist data with localStorage.",
        "Build Node.js programs with files, events, an HTTP server and a REST API consumed with fetch.",
        "Write automated tests with node:test and node:assert.",
        "Plan, build and test a complete multi-part JavaScript application.",
    ],
    "duration": "70 hours",
    "modules": _MODULES,
}

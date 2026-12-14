"""GO-101 Go Programming: course data for datasets/tools/course_gen.py (see datasets/tools/COURSE_SPEC.md)."""

import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MODULE_FILES = [f"m{i:02d}" for i in range(1, 19)]
MODULES = [importlib.import_module(name).MODULE for name in MODULE_FILES
           if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))]

COURSE = {
    "code": "GO-101",
    "title": "Go Programming",
    "subject": "Go",
    "fence": "go",
    "ext": "go",
    "tags": ["programming", "go", "golang", "concurrency", "backend", "rest-api", "testing"],
    "summary": (
        "A complete, hands-on Go course from the first program to a tested, concurrent REST API. You learn the "
        "language (types, control flow, functions, slices, maps, structs, methods, interfaces, pointers, errors), "
        "the toolchain (modules, packages, go test), concurrency with goroutines, channels, select and context, "
        "and practical work with files, JSON and HTTP servers. Every example is a complete program whose output "
        "is shown and was checked by running it. The course ends with a capstone URL-shortener API and a final assessment."
    ),
    "description": r"""
## About this course

Go is a small, fast, statically typed language designed at Google for building reliable software: command-line
tools, network services, cloud infrastructure (Docker, Kubernetes and Terraform are written in Go) and backend APIs.
This course teaches Go from zero to the level where you can design, build and test a concurrent HTTP service.

## Who it is for

- Beginners who know how to use a computer and a text editor and want a first serious programming language.
- Developers coming from Python, Java, JavaScript, C or C# who want to learn idiomatic Go.

No prior Go knowledge is needed. Basic familiarity with the command line (changing directories, running a
command) helps; Module 1 explains everything you need.

## How the course is organised

The course has 18 modules that move from **Beginner** (modules 1-5) through **Intermediate** (6-10) and
**Advanced** (11-14) to **Practical projects** (15-16), a **Capstone project** (17) and a **Final assessment** (18).
Every module has three sections:

1. **Concepts**: explanations with complete, runnable example programs, their exact output and a line-by-line explanation.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging exercise and a real-world scenario, with solutions.
3. **Assessment**: a quiz with an answer key and an assignment with requirements, a 100-point rubric and a reference solution.

## Installation in short

Install Go from the official download page (go.dev/dl) for Windows, macOS or Linux, then check it with
`go version`. Module 1 walks through each operating system, editor setup (VS Code with the official Go extension)
and creating your first module.

## Running the examples

Each module ends with a downloadable text file containing every example of that module. Save an example as
`main.go` in a folder that has a `go.mod` (create one with `go mod init example`) and run `go run main.go`.
All examples use only the Go standard library and were verified with Go 1.22.
""",
    "objectives": [
        "Install the Go toolchain on Windows, macOS or Linux, create modules and run, build and format Go programs.",
        "Use Go's types, variables, constants, operators, conditions, loops and functions correctly.",
        "Choose between arrays, slices and maps and use them idiomatically, including append, copy and sorting.",
        "Model data with structs, methods and interfaces, and explain value versus pointer semantics.",
        "Handle errors the Go way: returning, wrapping, inspecting with errors.Is/errors.As, defer, panic and recover.",
        "Organise code into packages and modules and manage dependencies with go.mod.",
        "Write concurrent programs with goroutines, channels, select, sync and context without data races.",
        "Read and write files, encode and decode JSON, and build HTTP servers and REST APIs with net/http.",
        "Write table-driven unit tests, HTTP handler tests with httptest, and benchmarks.",
        "Design, implement and test a complete concurrent REST service as a capstone project.",
    ],
    "duration": "70 hours",
    "modules": MODULES,
}

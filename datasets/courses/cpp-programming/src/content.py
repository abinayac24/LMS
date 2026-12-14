"""CPP-101 C++ Programming: course data for datasets/tools/course_gen.py (see COURSE_SPEC.md)."""

import importlib
from pathlib import Path

MODULE_FILES = [f"m{i:02d}" for i in range(1, 19) if (Path(__file__).parent / f"m{i:02d}.py").exists()]

COURSE = {
    "code": "CPP-101",
    "title": "C++ Programming",
    "subject": "C++",
    "fence": "cpp",
    "ext": "cpp",
    "tags": ["programming", "c++", "cpp", "modern c++", "c++20", "stl", "object-oriented programming",
             "data structures", "beginner", "intermediate", "advanced"],
    "summary": (
        "A complete, hands-on C++20 course from your first program to modern production C++: data types, control flow, "
        "functions, vectors and strings, references and pointers, OOP, inheritance, operator overloading, templates, STL "
        "containers, algorithms, lambdas, exceptions, file I/O, smart pointers, move semantics, concurrency, data "
        "structures, CLI design, and a capstone inventory system verified with GCC 13."
    ),
    "description": r"""
## About this course

C++ powers game engines, browsers, databases, trading systems, embedded devices and the cores of machine-learning
frameworks. This course teaches **modern C++ (C++20)** using only the standard library, starting from zero and
ending with a multi-part capstone project.

## Prerequisites

- No previous programming experience is required.
- A computer running Windows 10/11, macOS or Linux, and permission to install a compiler.
- Basic comfort with files, folders and a terminal.

## Installation (summary)

Module 1 walks you through it step by step, using official installers only:

- **Windows**: Visual Studio Community with the "Desktop development with C++" workload (MSVC), or GCC via MSYS2.
- **macOS**: `xcode-select --install` for Apple Clang.
- **Linux**: `build-essential` (Debian/Ubuntu), `gcc-c++` (Fedora) or `base-devel` (Arch).
- **Editor**: Visual Studio Code with Microsoft's C/C++ extension (or any IDE you prefer).

All examples compile with `g++ -std=c++20 -Wall -Wextra -pthread` without warnings.

## How the course is organised

18 modules in five stages: **Beginner** (1-5), **Intermediate** (6-9), **Advanced** (10-15),
**Practical projects** (16-17) and **Industry readiness** (18: capstone and final assessment).
Every module has three sections:

1. **Concepts**: explanations, tables and complete runnable examples with their exact output and a line-by-line explanation.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging task and a real-world scenario with solutions.
3. **Assessment**: a quiz with an answer key and a graded assignment with a rubric and reference solution.

Each module ends with a downloadable text file containing the source code of all its examples.
""",
    "objectives": [
        "Install a C++ toolchain on Windows, macOS or Linux and build single- and multi-file programs, including with CMake.",
        "Use fundamental types, operators, control flow and functions to solve problems correctly.",
        "Work with std::vector, std::array, std::string and std::string_view instead of raw arrays and C strings.",
        "Explain references, pointers, object lifetime and dynamic memory, and avoid leaks and dangling references.",
        "Design classes with constructors, destructors, encapsulation, inheritance, polymorphism and abstract interfaces.",
        "Overload operators and write function and class templates, constrained with C++20 concepts.",
        "Choose and use STL containers, iterators, algorithms and lambda expressions.",
        "Handle errors with exceptions and read and write files with fstream.",
        "Manage resources with RAII, smart pointers and move semantics following the rule of zero/five.",
        "Apply modern C++11-C++20 features (auto, structured bindings, optional, variant, ranges, concepts).",
        "Write simple, correct concurrent code with std::thread, std::mutex and std::async.",
        "Implement classic data structures and algorithms and reason about their complexity.",
        "Build, test and debug a complete multi-component C++ application.",
    ],
    "duration": "64 hours",
    "modules": [importlib.import_module(name).MODULE for name in MODULE_FILES],
}

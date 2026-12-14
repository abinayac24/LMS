"""KOT-101 Kotlin Programming: course data for datasets/tools/course_gen.py (see datasets/tools/COURSE_SPEC.md).

Each module lives in its own file (m01.py ... m18.py) defining MODULE; this file assembles them.
"""

import importlib

MODULE_FILES = [f"m{i:02d}" for i in range(1, 19)]

COURSE = {
    "code": "KOT-101",
    "title": "Kotlin Programming",
    "subject": "Kotlin",
    "fence": "kotlin",
    "ext": "kt",
    "tags": ["programming", "kotlin", "jvm", "android", "coroutines", "flow", "jetpack-compose", "beginner", "intermediate"],
    "summary": (
        "A complete, hands-on Kotlin course from first program to industry-ready code: variables, types and null "
        "safety, control flow, functions and lambdas, collections, object-oriented programming with classes, "
        "interfaces, data, sealed and enum classes, extension and higher-order functions, generics, exceptions, "
        "file handling, coroutines and Flow, testing with kotlin.test, Android and Jetpack Compose basics, "
        "real-world projects and a coroutine-based capstone. Every runnable example comes with its exact output."
    ),
    "description": r"""
## About this course

Kotlin is a modern, statically typed language created by JetBrains. It runs on the Java Virtual Machine (JVM),
is the preferred language for Android development, and is widely used for server-side services, command-line
tools and multiplatform libraries. This course teaches the language itself first, with small complete programs
you run on your own computer, and then applies it to coroutines, Flow, testing and Android.

## Prerequisites

- Comfortable using a computer, a text editor and a terminal (Command Prompt/PowerShell, macOS Terminal or a Linux shell).
- No previous programming experience is strictly required, but some exposure to any language (Python, Java,
  JavaScript, C) makes the first modules faster.
- For the Android module: a computer able to run Android Studio (8 GB RAM minimum, 16 GB recommended).

## Tools

- **JDK 17 or 21** (any OpenJDK build, e.g. Eclipse Temurin or the JDK bundled with IntelliJ IDEA).
- **IntelliJ IDEA** (Community Edition is free) for modules 1 to 15 and the projects.
- **Kotlin command-line compiler `kotlinc`** (optional, from the official GitHub releases) to compile single files.
- **Android Studio** for module 16 only.
- The examples were written for **Kotlin 2.0** on **JDK 21**; coroutine and Flow examples use
  **kotlinx.coroutines 1.8**.

Module 1 walks through installing everything on Windows, macOS and Linux.

## How the course is organised

Eighteen modules move from beginner to intermediate, advanced, practical projects and industry readiness.
Every module has three sections:

1. **Concepts**: two or three lessons with explanations, complete runnable examples, their exact output and a
   line-by-line explanation, followed by common mistakes.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging exercise and a real-world
   scenario, with solutions.
3. **Assessment**: a quiz with an answer key and a programming assignment with a 100-point rubric and a reference
   solution.

The last module contains the capstone project (an expense tracker that uses coroutines and Flow) and the final
assessment. Each module's last lesson has a downloadable text file with every example of that module.
""",
    "objectives": [
        "Install a Kotlin toolchain (JDK, IntelliJ IDEA, kotlinc) and compile and run Kotlin programs from the IDE and the command line.",
        "Use variables, basic types, strings, operators, conditions, loops and ranges to write correct programs.",
        "Apply Kotlin's null-safety features (nullable types, safe calls, Elvis operator, smart casts) to eliminate null-pointer errors.",
        "Write functions with default and named arguments, lambdas, higher-order functions, inline functions and extension functions.",
        "Process data with Kotlin collections and their functional operations (map, filter, groupBy, fold, sequences).",
        "Design object-oriented programs with classes, constructors, inheritance, interfaces, data classes, sealed classes, enums and generics.",
        "Handle errors with exceptions and Result, and read and write text files safely with use.",
        "Write concurrent code with coroutines (launch, async, structured concurrency, cancellation) and stream data with Flow.",
        "Write unit tests with kotlin.test and JUnit and run them with Gradle.",
        "Explain the structure of an Android app and build a simple Jetpack Compose user interface in Android Studio.",
        "Build complete, well-structured Kotlin applications, including a coroutine-based capstone project.",
    ],
    "duration": "70 hours",
    "modules": [importlib.import_module(name).MODULE for name in MODULE_FILES],
}

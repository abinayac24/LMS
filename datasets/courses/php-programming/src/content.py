"""PHP-101 PHP Programming: course data for datasets/tools/course_gen.py (see datasets/tools/COURSE_SPEC.md)."""

import importlib
from pathlib import Path

MODULE_FILES = [f"m{i:02d}" for i in range(1, 19) if (Path(__file__).parent / f"m{i:02d}.py").exists()]

DESCRIPTION = r"""
## About this course

PHP Programming takes you from your first `echo` statement to building a small, secure web application with a
database, a JSON API and a clean folder structure. PHP runs a large share of the web (WordPress, Laravel,
Symfony, Drupal and countless custom systems), so the skills transfer directly to real jobs.

The course is practical: every concept lesson contains complete programs with their exact output, every module
ends with graded exercises, a quiz and an assignment, and the last modules are a capstone project and a final
assessment.

## Prerequisites

- Comfortable using a computer, installing software and working with files and folders.
- Basic HTML (forms, links, headings) helps for the web modules but is explained when needed.
- No previous programming experience is required.

## Installation

Module 1 walks you through installing PHP 8.3 (or newer) from official sources on Windows, macOS and Linux,
optionally with a bundled stack (XAMPP or Laragon), plus Composer. All examples run from the command line with
`php main.php`; web examples are written so their logic can also run on the command line, and the few that
genuinely need a browser explain how to start the built-in server with `php -S localhost:8000`.

## How the course is organised

| Stage | Modules |
|---|---|
| Beginner | 1 Getting started, 2 Variables, types and operators, 3 Control flow, 4 Functions, 5 Arrays, 6 Strings |
| Intermediate | 7 Forms, 8 Sessions and cookies, 9 Files, 10 Classes, 11 Inheritance, interfaces and traits, 12 Exceptions |
| Advanced | 13 MySQL and PDO, 14 Authentication and security, 15 REST APIs, 16 Composer, namespaces and MVC |
| Projects and readiness | 17 Real-world projects and capstone, 18 Final assessment |

Each module has three sections: concept lessons, a practice lesson (beginner, intermediate and advanced
exercises with solutions) and an assessment (quiz with answer key, plus an assignment with a rubric and a
reference solution). Every module also offers a downloadable text file with all of its source code.
"""

COURSE = {
    "code": "PHP-101",
    "title": "PHP Programming",
    "subject": "PHP",
    "fence": "php",
    "ext": "php",
    "tags": ["programming", "php", "web development", "backend", "pdo", "mysql", "oop", "security", "rest api"],
    "summary": (
        "A complete, hands-on PHP 8 course: language fundamentals, arrays and strings, forms, sessions and "
        "cookies, files, object-oriented programming, exceptions, databases with PDO and prepared statements, "
        "authentication and web security, REST APIs, Composer and MVC, ending with a capstone project and a "
        "final assessment. Every example is a complete program with its exact output."
    ),
    "description": DESCRIPTION.strip("\n"),
    "objectives": [
        "Install PHP and Composer on Windows, macOS or Linux and run scripts from the command line and the built-in server.",
        "Write correct PHP using variables, types, operators, conditions, loops and functions with type declarations.",
        "Process data with indexed and associative arrays, string functions and regular expressions.",
        "Handle HTML forms, GET and POST data, sessions and cookies safely, with validation and output escaping.",
        "Read and write text, CSV and JSON files.",
        "Design object-oriented programs with classes, inheritance, interfaces, traits, enums and namespaces.",
        "Handle errors with exceptions and custom exception types.",
        "Use PDO with prepared statements and transactions to work with MySQL or SQLite databases.",
        "Implement password-based authentication and defend against XSS, CSRF and SQL injection.",
        "Build a small JSON REST API with a front controller, organised with Composer autoloading and an MVC structure.",
    ],
    "duration": "70 hours",
    "modules": [importlib.import_module(name).MODULE for name in MODULE_FILES],
}

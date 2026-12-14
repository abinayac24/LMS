"""SQL-101 SQL and Database Programming (PostgreSQL 16). Course data for datasets/tools/course_gen.py."""

import importlib

MODULE_NAMES = [f"m{i:02d}" for i in range(1, 17)]


def _fix_error_paths(modules: list) -> None:
    """psql prefixes an error with the script path and line. The verifier runs every example from
    /w/<example id>/main.sql, so an expected error line written as 'psql:main.sql:N:' is rewritten to that
    path here (the example id is derived exactly as course_gen.py derives it)."""
    for mi, mod in enumerate(modules, 1):
        li = 0
        for sec in mod["sections"]:
            for lesson in sec["lessons"]:
                li += 1
                lkey = f"m{mi:02d}-l{li:02d}"
                items = [(f"{lkey}-c{ci}", c) for ci, c in enumerate(lesson.get("code", []), 1)]
                if lesson.get("assignment"):
                    items.append((f"{lkey}-a1", lesson["assignment"]["solution"]))
                for cid, code in items:
                    if code.get("expect_fail") and code.get("output"):
                        code["output"] = code["output"].replace("psql:main.sql:", f"psql:/w/{cid}/main.sql:")


_modules = [importlib.import_module(n).MODULE for n in MODULE_NAMES]
_fix_error_paths(_modules)

COURSE = {
    "code": "SQL-101",
    "title": "SQL and Database Programming",
    "subject": "SQL",
    "fence": "sql",
    "ext": "sql",
    "tags": ["programming", "sql", "postgresql", "databases", "plpgsql", "database-design", "data"],
    "summary": (
        "A complete, hands-on SQL and database programming course using PostgreSQL 16: relational concepts, tables, "
        "types, constraints, CRUD and upsert, filtering, grouping, joins, subqueries, views, CTEs, window functions, "
        "PL/pgSQL functions and procedures, triggers, transactions, ACID, normalisation, indexing, EXPLAIN ANALYZE, "
        "security, backup, and a capstone library database verified on PostgreSQL 16."
    ),
    "description": """\
## About this course

This course teaches SQL, the language used to define, change and query relational databases, together with
the database programming features that real applications rely on: functions, procedures, triggers and
transactions. It also teaches you how to **design** a database, keep it fast and keep it safe.

**Dialect: PostgreSQL 16.** All examples are written for and tested on PostgreSQL 16. Most of what you learn
is standard SQL and works in every relational database. Where MySQL, SQL Server or SQLite behave differently
(for example auto-increment columns, string concatenation, `LIMIT` versus `TOP`, or procedural languages),
the lesson says so briefly. Those other systems are not run in this course.

## Prerequisites

- Comfortable using a computer, installing software and working with files and folders.
- Basic use of a terminal (opening it, changing directory, running a command) helps; module 1 shows what you need.
- No programming or database experience is required. Some experience with any programming language makes
  the PL/pgSQL modules easier, but they start from the basics.

## Installation

Module 1 walks you through installing PostgreSQL 16 from the official sources on Windows, macOS and Linux,
using the `psql` command-line client and the pgAdmin graphical tool, and running your first query.

## How the course is organised

The course has 16 modules that move from beginner to intermediate, advanced, practical projects and industry
readiness. Every module has three sections:

1. **Concepts**: lessons with explanations, tables, complete example scripts, their exact output and a
   line-by-line explanation, followed by common mistakes.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging exercise and a real-world
   scenario, with solutions.
3. **Assessment**: a quiz with an answer key, and an assignment with requirements, a 100-point rubric and a
   reference solution.

Module 16 contains the capstone project (a library management database with reports) and the final
assessment. Every example script creates its own tables, so you can run it in a new, empty database with
`psql -X -v ON_ERROR_STOP=1 -f main.sql`. The last lesson of each module has a downloadable file with every
script of that module.
""",
    "objectives": [
        "Explain what relational databases are and how tables, rows, keys and relationships model real data.",
        "Install PostgreSQL 16 and work with databases using psql and pgAdmin.",
        "Create databases and tables with suitable data types and constraints that protect data integrity.",
        "Insert, update, delete and upsert data safely, using RETURNING and transactions.",
        "Write SELECT queries with filtering, sorting, aggregation, grouping, joins, subqueries and set operations.",
        "Use views, common table expressions (including recursive ones) and window functions for reporting.",
        "Write PL/pgSQL functions, procedures and triggers that implement business rules in the database.",
        "Control concurrency with transactions, isolation levels and locking.",
        "Design normalised schemas from requirements and explain the trade-offs of denormalisation.",
        "Read query plans with EXPLAIN and use indexes to make slow queries fast.",
        "Secure a database with roles and privileges, prevent SQL injection, and plan backup and recovery.",
        "Build a complete database project with a schema, business rules and reports.",
    ],
    "duration": "70 hours",
    "modules": _modules,
}

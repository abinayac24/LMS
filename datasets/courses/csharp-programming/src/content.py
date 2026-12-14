"""CS-101 C# Programming: course data for datasets/tools/course_gen.py (see datasets/tools/COURSE_SPEC.md).

Each module lives in its own file mNN.py defining MODULE. All strings are raw strings (r'''...''') so that
C# escape sequences such as "\n" reach the package unchanged.
"""

import importlib

MODULE_FILES = [f"m{i:02d}" for i in range(1, 19)]

COURSE = {
    "code": "CS-101",
    "title": "C# Programming",
    "subject": "C#",
    "fence": "csharp",
    "ext": "cs",
    "tags": ["programming", "c#", "csharp", ".net", "oop", "linq", "async", "beginner", "intermediate"],
    "summary": (
        "A complete C# course on .NET 8 in 18 modules: installing the SDK and tools, types, control flow, methods, "
        "collections, strings, object-oriented programming, interfaces, exceptions, generics, delegates and events, "
        "LINQ, files and JSON, async/await, an introduction to Entity Framework Core, ASP.NET Core and unit testing, "
        "real-world projects and a capstone, with runnable examples, exercises, quizzes and assignments."
    ),
    "description": r'''## About this course

C# is a modern, type-safe, object-oriented language from Microsoft that runs on .NET, a free, open-source and
cross-platform runtime. It is used for web back ends (ASP.NET Core), desktop and mobile applications, cloud services,
games (Unity) and tooling. This course takes you from your first `Console.WriteLine` to asynchronous programs, LINQ
queries and a complete capstone application.

## Prerequisites

- Comfortable using a computer, installing software and working with files and folders.
- No previous programming experience is required; if you already know another language you will move faster.
- A computer running Windows 10/11, macOS 12 or newer, or a current 64-bit Linux distribution.

## Installation in short

Install the **.NET 8 SDK** from the official site (dot.net), then an editor: **Visual Studio 2022** (Windows),
or **Visual Studio Code** with the **C# Dev Kit** extension (Windows, macOS, Linux). Module 1 walks through every step
and shows how to check the installation with `dotnet --info`.

## How the course is organised

Each of the 18 modules has three parts:

1. **Concepts**: lessons with explanations, tables and complete runnable examples with their exact output.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging task and a real-world scenario,
   with solutions.
3. **Assessment**: a knowledge check (quiz with answer key) and an assignment with a rubric and a reference solution.

Modules 1-6 cover the fundamentals, 7-12 object-oriented and intermediate C#, 13-15 LINQ, files and asynchronous
code, 16-17 the wider .NET ecosystem (Entity Framework Core, ASP.NET Core, unit testing) and real-world projects,
and module 18 the capstone project and the final assessment.

## Running the examples

Every module ends with a downloadable text file containing all its examples. Each example is a complete
`Program.cs` for a .NET 8 console project: create a project with `dotnet new console -o Example`, replace
`Program.cs` with the example and run `dotnet run` inside the folder. The examples use only the .NET base class
library, except the Entity Framework Core, ASP.NET Core and xUnit examples, which explain the extra packages and
project templates they need.
''',
    "objectives": [
        "Install the .NET SDK and use Visual Studio, VS Code or the dotnet CLI to create, build and run C# projects.",
        "Use C# types, operators, conditionals, loops and methods to solve problems.",
        "Store and process data with arrays, lists, dictionaries, sets and strings.",
        "Design programs with classes, constructors, properties, inheritance, polymorphism, interfaces and abstract classes.",
        "Handle errors with exceptions and write reusable code with generics, delegates, lambdas and events.",
        "Query and transform data with LINQ, and read and write text, CSV and JSON files.",
        "Write responsive asynchronous code with async/await and tasks.",
        "Explain the basics of Entity Framework Core, ASP.NET Core minimal APIs and unit testing with xUnit.",
        "Plan, build and test a complete console application as a capstone project.",
    ],
    "duration": "70 hours",
    "modules": [importlib.import_module(name).MODULE for name in MODULE_FILES],
}

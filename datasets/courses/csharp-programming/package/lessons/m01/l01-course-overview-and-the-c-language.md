## Learning objectives

By the end of this lesson you will be able to:

- describe what C# is and what kinds of software it is used for,
- explain the relationship between C#, the .NET runtime and the base class library,
- describe how C# source code becomes a running program,
- follow the structure of this course and run its downloadable examples.

## What is C#?

**C#** (pronounced "C sharp") is a general-purpose programming language created at Microsoft by a team led by
Anders Hejlsberg. The first version shipped in 2002 together with the .NET Framework. Since then the language has
gained a new version roughly every year; this course uses **C# 12**, which ships with **.NET 8**, a long-term support
(LTS) release.

C# has a few characteristics that shape everything you will write:

| Characteristic | What it means for you |
|---|---|
| Statically typed | Every variable has a type known at compile time. Many mistakes are caught before the program runs. |
| Object-oriented | Programs are built from classes and objects with fields, properties and methods. |
| Multi-paradigm | Besides objects, C# supports functional ideas (lambdas, LINQ, records, pattern matching). |
| Memory-managed | A garbage collector frees memory you no longer use; you do not call `free` yourself. |
| Cross-platform | The same program runs on Windows, macOS and Linux. |
| Open source | The compiler (Roslyn) and the runtime are developed in the open on GitHub. |

## What is .NET?

People often say "C#" and ".NET" together, but they are different things:

- **C#** is the *language*: its keywords, grammar and rules.
- **.NET** is the *platform*: the runtime that executes programs (the **CLR**, Common Language Runtime), a large
  **base class library** (collections, files, text, networking, JSON, threading ...) and the tools (the `dotnet`
  command line interface, the compiler, the NuGet package manager).

Other languages, such as F# and Visual Basic, also run on .NET and can use the same libraries.

You may meet older names. The **.NET Framework** (versions 1.0 to 4.8) is the original Windows-only platform and is
still maintained for existing applications. **.NET Core** was the cross-platform rewrite; from version 5 it is simply
called **.NET** (5, 6, 7, 8 ...). New projects should use the current .NET, not the .NET Framework.

## From source code to a running program

C# is compiled, but not directly to machine code:

1. You write source files with the `.cs` extension.
2. The C# compiler turns them into **IL** (Intermediate Language) stored in an *assembly*, a `.dll` file.
3. When you run the program, the .NET runtime loads the assembly and its **JIT** (just-in-time) compiler translates
   the IL into native machine code for your processor, method by method.

```text
Program.cs  --(C# compiler)-->  MyApp.dll (IL)  --(runtime + JIT)-->  native code running on your CPU
```

This two-step design is why the same `.dll` runs on Windows, macOS and Linux: only the runtime is platform-specific.
In practice you rarely think about it: the command `dotnet run` compiles and starts your program in one step.

## Where C# is used

| Area | Typical technology |
|---|---|
| Web APIs and web sites | ASP.NET Core (introduced in module 16) |
| Database access | Entity Framework Core (module 16) |
| Desktop applications | WPF, Windows Forms, .NET MAUI |
| Mobile applications | .NET MAUI |
| Games | Unity, Godot (C# scripting) |
| Cloud services and tools | Azure Functions, background workers, command-line tools |

The language you learn in this course is the same in all of these; only the libraries differ.

## Prerequisites

You do not need previous programming experience. You do need to be comfortable installing software, creating folders
and opening a terminal (Command Prompt or PowerShell on Windows, Terminal on macOS and Linux). If you already know
Python, Java or JavaScript, you will recognise many ideas; pay attention to the places where C# is stricter, mainly
types and null handling.

## How this course is organised

The course has 18 modules. Each module contains:

1. **Concepts**: explanations with complete, runnable examples. Every example shows the exact output it produces.
2. **Practice**: exercises graded beginner, intermediate and advanced, including a debugging task and a real-world
   scenario, with solutions.
3. **Assessment**: a knowledge check (questions first, answer key at the end) and an assignment with requirements,
   a 100-point rubric and a reference solution.

| Modules | Stage |
|---|---|
| 1-6 | Fundamentals: setup, types, operators, control flow, methods, collections, strings |
| 7-12 | Object-oriented and intermediate C#: classes, inheritance, interfaces, exceptions, generics, delegates and events |
| 13-15 | Working with data: LINQ, files and JSON, asynchronous programming |
| 16-17 | Industry readiness: Entity Framework Core, ASP.NET Core, unit testing, real-world projects |
| 18 | Capstone project and final assessment |

## How to run the downloadable examples

The last lesson of each module has a downloadable file, *Module N source code (all examples)*. Inside it every
example starts with a line such as:

```text
=== Hello world [m01-l03-c1]  ===
```

followed by the complete source. Every example is a complete `Program.cs` for a .NET 8 console project. To run one:

1. Open a terminal and create a project: `dotnet new console -o Example1`
2. Open `Example1/Program.cs` in your editor and replace its contents with the example.
3. In the terminal, run `cd Example1` and then `dotnet run`.

Some examples read keyboard input or command-line arguments. The lesson shows the input that was used ("Input used
for this run"); type the same input to get the same output. For arguments, put them after `--`, for example
`dotnet run -- Ada Lovelace`.

The examples in modules 16 and 17 that use Entity Framework Core, ASP.NET Core or xUnit need extra packages or a
different project template; those lessons give the exact commands.

## Common mistakes

- **Confusing C# and .NET.** C# is the language, .NET the runtime and libraries. Error messages may come from either.
- **Installing the .NET Framework instead of the .NET SDK.** The .NET Framework is Windows-only and old; you need the
  .NET 8 SDK (the SDK includes the runtime).
- **Installing only the runtime.** The runtime can run programs but cannot build them. Developers need the SDK.
- **Following tutorials for very old C# versions.** Code from 2010 still compiles, but modern C# has simpler ways to
  do many things (top-level statements, string interpolation, pattern matching). Prefer current documentation.

## Key points

- C# is a statically typed, object-oriented, cross-platform language; .NET is the platform it runs on.
- Source code is compiled to IL in a `.dll`; the runtime's JIT compiler turns it into native code.
- This course uses .NET 8 and C# 12; every example is a complete console program with its exact output.

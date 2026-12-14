MODULE = {
    "title": "Getting Started with C# and .NET",
    "description": "What C# and .NET are, installing the SDK and an editor on Windows, macOS and Linux, the dotnet CLI, and your first programs.",
    "sections": [
        {
            "title": "Concepts",
            "description": "Course overview, toolchain setup and the structure of a C# program.",
            "lessons": [
                {
                    "title": "Course Overview and the C# Language",
                    "minutes": 30,
                    "body": r'''## Learning objectives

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
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/", "A tour of the C# language (Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/core/introduction", "Introduction to .NET (Microsoft Learn)"),
                    ],
                },
                {
                    "title": "Installing the .NET SDK and Choosing an Editor",
                    "minutes": 40,
                    "body": r'''## Learning objectives

By the end of this lesson you will be able to:

- install the .NET 8 SDK on Windows, macOS or Linux from official sources,
- check the installation with `dotnet --version`, `dotnet --list-sdks` and `dotnet --info`,
- set up Visual Studio 2022 or Visual Studio Code with the C# Dev Kit,
- explain what the SDK, the runtime and an IDE each provide.

## What you need

| Component | Purpose | Required? |
|---|---|---|
| .NET SDK | Compiler, `dotnet` CLI, project templates, runtime | Yes |
| An editor or IDE | Writing code with highlighting, completion and debugging | Strongly recommended |
| A terminal | Running `dotnet` commands | Yes (built into every OS) |

The **SDK** (Software Development Kit) contains everything needed to build programs, *including* the runtime. The
**runtime** alone only runs programs that are already built: that is what end users of your software install.
Always install the **SDK** on a development machine.

Use only official sources: the .NET download page at **dot.net** (https://dotnet.microsoft.com/download), the
Microsoft Learn installation guides, your operating system's official package manager, or the Visual Studio
installer. Avoid "free download" sites that repackage installers.

## Installing on Windows

**Option 1: the SDK installer.** Open https://dotnet.microsoft.com/download, choose **.NET 8.0**, and download the
**SDK** installer for Windows **x64** (or **Arm64** on an Arm laptop). Run the `.exe` and accept the defaults.

**Option 2: winget.** Windows 10/11 include the official package manager `winget`. In PowerShell:

```text
winget install Microsoft.DotNet.SDK.8
```

**Option 3: Visual Studio 2022.** The Visual Studio installer installs the SDK as part of the **ASP.NET and web
development** or **.NET desktop development** workloads (see below).

## Installing on macOS

Download the **.NET 8.0 SDK** installer (`.pkg`) for your processor from the download page: **Arm64** for Apple
silicon (M1 or newer), **x64** for older Intel Macs. Open the package and follow the steps. The SDK is installed in
`/usr/local/share/dotnet` and the `dotnet` command is added to your path; open a *new* terminal window afterwards.

## Installing on Linux

Most distributions have .NET in their official repositories or in Microsoft's package repository. Typical commands:

| Distribution | Command |
|---|---|
| Ubuntu 22.04 / 24.04 | `sudo apt-get update && sudo apt-get install -y dotnet-sdk-8.0` |
| Fedora | `sudo dnf install dotnet-sdk-8.0` |
| Other distributions | Follow "Install .NET on Linux" on Microsoft Learn, or use the official `dotnet-install.sh` script |

Package names and the recommended source change between distribution releases, so check the Microsoft Learn page for
your exact version before installing.

## Checking the installation

Open a **new** terminal (so it sees the updated path) and run:

```text
dotnet --version
dotnet --list-sdks
dotnet --info
```

`dotnet --version` prints the SDK version that will be used in the current folder, for example `8.0.404`.
`dotnet --list-sdks` lists every installed SDK with its folder; you can have several side by side.
`dotnet --info` prints the SDK, the runtimes, the operating system and the architecture: copy this output when you ask
for help.

If the terminal says `dotnet` is not recognised, close and reopen it; on Windows, sign out and in again. If it still
fails, the SDK folder is not on your `PATH`.

## Choosing an editor

### Visual Studio 2022 (Windows)

A full **IDE** (integrated development environment) with a designer, debugger, profiler and test explorer.
The **Community** edition is free for students, open-source projects and small teams. Install it from
https://visualstudio.microsoft.com and choose these workloads in the installer:

- **.NET desktop development** (console, WPF, Windows Forms),
- **ASP.NET and web development** (needed in module 16).

To create a console app: *Create a new project* > *Console App* > name it > framework **.NET 8.0**. Press **F5** to
run with the debugger, **Ctrl+F5** to run without it.

(Visual Studio for Mac has been retired; on macOS use VS Code or JetBrains Rider.)

### Visual Studio Code with C# Dev Kit (Windows, macOS, Linux)

A lightweight, free editor. Install VS Code from https://code.visualstudio.com, then open the **Extensions** view
(Ctrl+Shift+X, or Cmd+Shift+X on macOS) and install **C# Dev Kit** from Microsoft. It brings in the **C#** extension
and the **.NET Install Tool** automatically, and adds:

- IntelliSense (completion, parameter hints) and error squiggles,
- a **Solution Explorer** panel,
- running and debugging with F5,
- a test explorer for unit tests.

C# Dev Kit is free for individuals, academia and open-source development; check its licence for commercial use.
Create a project from the Command Palette (*.NET: New Project...*) or from the terminal with the CLI (next lesson)
and then open the folder with *File > Open Folder*.

### Other editors

JetBrains **Rider** is a popular commercial cross-platform IDE (free for non-commercial use). Any text editor plus the
`dotnet` CLI is also enough: everything in this course can be done from the terminal.

## Which should you choose?

| Situation | Suggestion |
|---|---|
| Windows, want everything in one place | Visual Studio 2022 Community |
| macOS or Linux | VS Code + C# Dev Kit, or Rider |
| Low-powered machine | VS Code + C# Dev Kit |
| Learning what happens underneath | Any editor + the `dotnet` CLI |

## Common mistakes

- **Installing the runtime instead of the SDK.** `dotnet new` then fails with "No .NET SDKs were found".
- **Installing the x64 SDK on an Arm Mac** (or the reverse): it may work under emulation but is slower and confusing.
  Pick the installer that matches `uname -m` (arm64 or x86_64).
- **Keeping an old terminal open** after installation: the new `PATH` is not visible to it.
- **Mixing installation methods on Linux** (e.g. Microsoft's repository and the distribution's packages): this can
  produce "A fatal error occurred. The folder [/usr/share/dotnet/host/fxr] does not exist". Use one source.

## Key points

- Developers install the **.NET SDK**; users only need the runtime.
- Check with `dotnet --version` and `dotnet --info` in a new terminal.
- Visual Studio 2022 (Windows) and VS Code + C# Dev Kit (all platforms) are the main official editors.
''',
                    "links": [
                        ("https://dotnet.microsoft.com/en-us/download", ".NET downloads (dotnet.microsoft.com)"),
                        ("https://learn.microsoft.com/en-us/dotnet/core/install/", "Install .NET on Windows, Linux and macOS (Microsoft Learn)"),
                        ("https://code.visualstudio.com/docs/csharp/get-started", "Getting started with C# in VS Code (Visual Studio Code docs)"),
                    ],
                },
                {
                    "title": "Your First Program and the dotnet CLI",
                    "minutes": 45,
                    "body": r'''## Learning objectives

By the end of this lesson you will be able to:

- create, build and run a console project with the `dotnet` CLI,
- explain the files of a new project (`Program.cs`, the `.csproj` file, `bin` and `obj`),
- write a program with top-level statements and with an explicit `Main` method,
- print output with `Console.WriteLine` and `Console.Write`, read input and command-line arguments,
- read a compiler error message and fix it.

## Creating a project

In a terminal, in a folder where you keep your work:

```text
dotnet new console -o HelloApp
cd HelloApp
dotnet run
```

`dotnet new console` creates a project from the *console* template; `-o HelloApp` puts it in a new folder of that
name. `dotnet run` builds the project and runs it. You should see `Hello, World!`.

## What the template created

| Item | Purpose |
|---|---|
| `Program.cs` | Your source code |
| `HelloApp.csproj` | The project file: target framework, settings, package references (XML) |
| `obj/` | Intermediate build files (generated; never edit) |
| `bin/` | Build output: `bin/Debug/net8.0/HelloApp.dll` (generated) |

The project file is short:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
</Project>
```

- `OutputType Exe` makes an executable program rather than a library.
- `TargetFramework net8.0` selects .NET 8.
- `ImplicitUsings` automatically imports common namespaces such as `System`, `System.IO`,
  `System.Collections.Generic`, `System.Linq` and `System.Threading.Tasks`, so you can write `Console` instead of
  `System.Console`.
- `Nullable` turns on warnings that help you avoid null-reference errors (module 2).

## The most useful CLI commands

| Command | What it does |
|---|---|
| `dotnet new list` | Lists the installed project templates |
| `dotnet new console -o Name` | Creates a console project |
| `dotnet build` | Compiles the project into `bin/` and reports errors and warnings |
| `dotnet run` | Builds if needed, then runs |
| `dotnet run -- a b` | Runs and passes `a` and `b` as command-line arguments |
| `dotnet watch run` | Re-runs automatically every time you save a file |
| `dotnet clean` | Removes build output |
| `dotnet add package Name` | Adds a NuGet package (modules 16-17) |

## Top-level statements

The template's `Program.cs` contains a single line, `Console.WriteLine("Hello, World!");`. This style is called
**top-level statements**: the statements in the file *are* the program and run from top to bottom. Only one file in
a project may contain top-level statements.

Statements end with a semicolon `;`. `//` starts a comment that runs to the end of the line; `/* ... */` can span
several lines. C# is **case-sensitive**: `Console` works, `console` does not.

## The Main method

Before C# 9 every program needed an explicit class with a `Main` method, and you will see this form in a lot of
existing code. Top-level statements are compiled into exactly such a method for you. Both forms are equivalent; the
second example in this lesson shows the explicit version and how it receives command-line arguments in
`string[] args` (top-level statements can use `args` too).

## Output and input

- `Console.WriteLine(x)` prints `x` and then a line break; `Console.WriteLine()` prints an empty line.
- `Console.Write(x)` prints without a line break, useful for prompts.
- `Console.ReadLine()` reads one line typed by the user and returns it as a `string?`: the `?` means it can be
  `null` when there is no more input (for example when input is redirected from an empty file).
- **String interpolation**: a string prefixed with `$` can contain expressions in braces: `$"Hi {name}"`.

## Reading compiler errors

When code is wrong, `dotnet build` (and `dotnet run`) print errors like:

```text
Program.cs(1,39): error CS1002: ; expected
```

Read it as: file `Program.cs`, line 1, column 39, error code `CS1002`, message "; expected". Search for the code
(for example "CS1002") on Microsoft Learn for a detailed explanation. Fix the **first** error first: later errors
are often consequences of it.
''',
                    "code": [
                        {
                            "name": "Hello world with top-level statements",
                            "source": r'''// My first C# program: these statements run from top to bottom.
Console.WriteLine("Hello, C#!");
Console.WriteLine("Welcome to CS-101.");

/* Console.Write does not add a line break,
   so the next output continues on the same line. */
Console.Write("1 + 2 = ");
Console.WriteLine(1 + 2);''',
                            "output": r'''Hello, C#!
Welcome to CS-101.
1 + 2 = 3''',
                            "explain": r'''- Line 1 is a comment; the compiler ignores it.
- Lines 2-3 print two lines of text.
- The `/* ... */` comment spans two lines.
- `Console.Write("1 + 2 = ")` prints the text without a line break; `Console.WriteLine(1 + 2)` evaluates the
  expression `1 + 2`, prints `3` and ends the line.''',
                        },
                        {
                            "name": "An explicit Main method with command-line arguments",
                            "source": r'''namespace FirstApp;

internal class Program
{
    private static void Main(string[] args)
    {
        Console.WriteLine("Hello from Main!");
        Console.WriteLine($"Arguments received: {args.Length}");
        foreach (string arg in args)
        {
            Console.WriteLine($"- {arg}");
        }
    }
}''',
                            "args": ["Ada", "Lovelace"],
                            "output": r'''Hello from Main!
Arguments received: 2
- Ada
- Lovelace''',
                            "explain": r'''- `namespace FirstApp;` (a *file-scoped namespace*) groups the types of this file under the name `FirstApp`.
- `internal class Program` declares a class; `Main` is the **entry point** the runtime calls first.
- `static` means `Main` belongs to the class itself, not to an object; `void` means it returns nothing.
- `string[] args` receives the command-line arguments. This run used `dotnet run -- Ada Lovelace`, so `args`
  holds two strings.
- `args.Length` is the number of elements; `foreach` visits each one (loops are covered in module 3).
- A file with an explicit `Main` must not also contain top-level statements.''',
                        },
                        {
                            "name": "Reading a line of input",
                            "source": r'''Console.Write("What is your name? ");
string? name = Console.ReadLine();

Console.Write("Which city do you live in? ");
string? city = Console.ReadLine();

Console.WriteLine();
Console.WriteLine($"Nice to meet you, {name} from {city}!");
Console.WriteLine($"Your name has {name?.Length ?? 0} characters.");''',
                            "stdin": "Grace\nArlington\n",
                            "output": r'''What is your name? Which city do you live in?
Nice to meet you, Grace from Arlington!
Your name has 5 characters.''',
                            "explain": r'''- `Console.Write` shows a prompt and leaves the cursor on the same line.
- `Console.ReadLine()` waits for a line of input and returns it without the line break. Its type is `string?`
  because it returns `null` at the end of the input.
- In this recorded run the input came from a file, so the typed text is not echoed: both prompts appear on one line.
  When you type at the keyboard you will see your input after each prompt.
- `Console.WriteLine()` with no argument ends that line.
- `name?.Length ?? 0` reads `Length` only when `name` is not null, otherwise uses `0` (operators `?.` and `??`
  are explained in module 2).''',
                        },
                        {
                            "name": "A compile error: missing semicolon",
                            "source": r'''Console.WriteLine("Missing semicolon")''',
                            "expect_fail": True,
                            "check": "none",
                            "output": r'''Program.cs(1,39): error CS1002: ; expected''',
                            "explain": r'''- The statement has no `;` at the end, so the compiler reports **CS1002** at line 1, column 39 (just after the
  closing parenthesis) and no program is produced.
- Add the semicolon and build again. The exact text may also include the project file name in brackets, for
  example `[HelloApp.csproj]`.''',
                        },
                    ],
                    "after": r'''## Common mistakes

- **Writing `console.writeline`.** C# is case-sensitive; the class is `Console`, the method `WriteLine`.
- **Forgetting the semicolon** at the end of a statement (CS1002).
- **Running `dotnet run` in the wrong folder.** It needs a folder containing a `.csproj` file; otherwise it reports
  "Couldn't find a project to run".
- **Putting top-level statements in two files**, or mixing them with a `Main` method: the compiler reports that only
  one compilation unit can have top-level statements.
- **Forgetting `--` before program arguments.** `dotnet run Ada` treats `Ada` as an option for `dotnet`; use
  `dotnet run -- Ada`.
- **Editing files in `bin/` or `obj/`.** They are regenerated on every build.

## Key points

- `dotnet new console -o Name`, `dotnet build`, `dotnet run` are the core workflow.
- Top-level statements are the modern, short form; `static void Main(string[] args)` is the classic form.
- Read errors as file(line,column): code: message, and fix the first one first.
''',
                    "links": [
                        ("https://learn.microsoft.com/en-us/dotnet/core/tools/", ".NET CLI overview (Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/program-structure/top-level-statements", "Top-level statements (Microsoft Learn)"),
                        ("https://learn.microsoft.com/en-us/dotnet/core/tutorials/with-visual-studio-code", "Create a .NET console application using Visual Studio Code (Microsoft Learn)"),
                    ],
                },
            ],
        },
        {
            "title": "Practice",
            "description": "Graded exercises on the first programs.",
            "lessons": [
                {
                    "title": "Hands-on Exercises: First Programs",
                    "minutes": 45,
                    "body": r'''## Learning objectives

- Practise creating, editing and running console projects.
- Use `Console.Write`, `Console.WriteLine`, `Console.ReadLine` and command-line arguments.
- Find and fix typical beginner errors.

Create a new project for each exercise (`dotnet new console -o Ex1` ...) or reuse one project and replace
`Program.cs` each time. Try each exercise before you read its solution.

## Exercise 1 (beginner): a banner

Print the banner below exactly, using one `Console.WriteLine` per line.

```text
+----------------------+
|  Learning C# today!  |
+----------------------+
```

*Hint:* count the characters: the middle line must be as wide as the borders (24 characters).

## Exercise 2 (beginner): arithmetic in output

Print the results of `7 + 5`, `7 - 5`, `7 * 5` and `7 / 5` on separate lines in the form `7 + 5 = 12`. Observe
the last one: what does `7 / 5` print, and why? (Integer division is explained in module 2.)

## Exercise 3 (intermediate): a greeting from input

Ask for a first name and a favourite programming language, then print
`Hello <name>! Good luck with <language>.` See the solution for the exact prompts.

## Exercise 4 (advanced): arguments

Write a program that prints how many command-line arguments it received and then each argument on its own line,
numbered from 1, for example `1: red`. Run it with `dotnet run -- red green blue`. If there are no arguments, print
`No arguments given.` instead (use `if (args.Length == 0)`; conditionals come in module 3, but this one is simple).

## Exercise 5 (debugging): fix the program

The following program does not compile. Find **three** errors before reading the explanation.

```csharp
console.WriteLine("Start")
Console.WriteLine("Total: " + 10);
Console.Writeline("End");
```

## Exercise 6 (real-world scenario): a café receipt header

A small café wants its till program to print a header for every receipt. Print:

```text
==============================
        CORNER CAFE
   12 Market Street, Leeds
==============================
Receipt no. 1042
```

The receipt number comes from the first command-line argument.
''',
                    "code": [
                        {
                            "name": "Solution 1: banner",
                            "source": r'''Console.WriteLine("+----------------------+");
Console.WriteLine("|  Learning C# today!  |");
Console.WriteLine("+----------------------+");''',
                            "output": r'''+----------------------+
|  Learning C# today!  |
+----------------------+''',
                            "explain": "Each line is a separate string literal; the text inside the quotes is printed exactly as written.",
                        },
                        {
                            "name": "Solution 2: arithmetic in output",
                            "source": r'''Console.WriteLine("7 + 5 = " + (7 + 5));
Console.WriteLine("7 - 5 = " + (7 - 5));
Console.WriteLine("7 * 5 = " + (7 * 5));
Console.WriteLine("7 / 5 = " + (7 / 5));
Console.WriteLine("7 / 5.0 = " + (7 / 5.0));''',
                            "output": r'''7 + 5 = 12
7 - 5 = 2
7 * 5 = 35
7 / 5 = 1
7 / 5.0 = 1.4''',
                            "explain": r'''- The parentheses matter: without them `"7 + 5 = " + 7 + 5` would join the text with `7` and then `5`,
  printing `7 + 5 = 75`.
- `7 / 5` divides two integers, so the fractional part is discarded and the result is `1`.
- `7 / 5.0` involves a `double`, so the result is `1.4`.''',
                        },
                        {
                            "name": "Solution 3: greeting from input",
                            "source": r'''Console.Write("First name: ");
string? name = Console.ReadLine();
Console.Write("Favourite language: ");
string? language = Console.ReadLine();
Console.WriteLine();
Console.WriteLine($"Hello {name}! Good luck with {language}.");''',
                            "stdin": "Linus\nC#\n",
                            "output": r'''First name: Favourite language:
Hello Linus! Good luck with C#.''',
                            "explain": "As in the lesson example, the redirected input is not echoed, so both prompts appear on one line; at the keyboard you will see what you type.",
                        },
                        {
                            "name": "Solution 4: listing arguments",
                            "source": r'''if (args.Length == 0)
{
    Console.WriteLine("No arguments given.");
}
else
{
    Console.WriteLine($"Received {args.Length} argument(s):");
    for (int i = 0; i < args.Length; i++)
    {
        Console.WriteLine($"{i + 1}: {args[i]}");
    }
}''',
                            "args": ["red", "green", "blue"],
                            "output": r'''Received 3 argument(s):
1: red
2: green
3: blue''',
                            "explain": r'''- Top-level statements can use `args` directly.
- Array indexes start at 0, so the program prints `i + 1` to number from 1.''',
                        },
                        {
                            "name": "Solution 5: the corrected program",
                            "source": r'''Console.WriteLine("Start");
Console.WriteLine("Total: " + 10);
Console.WriteLine("End");''',
                            "output": r'''Start
Total: 10
End''',
                            "explain": r'''The three errors were: `console` must be `Console` (CS0103: the name does not exist), the first statement had
no semicolon (CS1002), and `Writeline` must be `WriteLine` (CS0117: 'Console' does not contain a definition for
'Writeline'). All three come from C#'s case-sensitivity and its statement terminator.''',
                        },
                        {
                            "name": "Solution 6: café receipt header",
                            "source": r'''string receiptNumber = args.Length > 0 ? args[0] : "0000";

Console.WriteLine("==============================");
Console.WriteLine("        CORNER CAFE");
Console.WriteLine("   12 Market Street, Leeds");
Console.WriteLine("==============================");
Console.WriteLine($"Receipt no. {receiptNumber}");''',
                            "args": ["1042"],
                            "output": r'''==============================
        CORNER CAFE
   12 Market Street, Leeds
==============================
Receipt no. 1042''',
                            "explain": r'''- `args.Length > 0 ? args[0] : "0000"` uses the conditional operator (module 2): take the first argument if
  there is one, otherwise a default, so the program never fails when started without arguments.
- The rest is plain output; in a real till system the shop details would come from configuration.''',
                        },
                    ],
                },
            ],
        },
        {
            "title": "Assessment",
            "description": "Knowledge check and assignment for module 1.",
            "lessons": [
                {
                    "title": "Knowledge Check: Getting Started",
                    "minutes": 20,
                    "body": r'''## Learning objectives

- Check your understanding of C#, .NET, the SDK, the CLI and the structure of a program.

Answer every question, then compare with the answer key at the end.
''',
                    "quiz": [
                        {"type": "mcq", "q": "What must a developer install to build C# programs?",
                         "options": [".NET runtime", ".NET SDK", ".NET Framework 4.8", "Only Visual Studio Code"],
                         "answer": 1,
                         "explain": "The SDK contains the compiler, the CLI and the runtime. The runtime alone only runs programs; VS Code is an editor and needs the SDK."},
                        {"type": "truefalse", "q": "C# source code is compiled directly to native machine code by `dotnet build`.",
                         "answer": False,
                         "explain": "It is compiled to IL in a .dll; the runtime's JIT compiler produces machine code when the program runs."},
                        {"type": "mcq", "q": "Which command creates a new console project in a folder named `Calc`?",
                         "options": ["dotnet create console Calc", "dotnet new console -o Calc", "dotnet run console Calc", "dotnet build -new Calc"],
                         "answer": 1, "explain": "`dotnet new <template> -o <folder>` creates a project from a template."},
                        {"type": "output", "q": "What does this program print?",
                         "code": 'Console.Write("A");\nConsole.WriteLine("B");\nConsole.Write("C");',
                         "answer": "AB on the first line, then C on the second line.",
                         "explain": "`Write` adds no line break, `WriteLine` ends the line after B, and C starts the next line."},
                        {"type": "multi", "q": "Which statements about the `.csproj` file are true?",
                         "options": ["It selects the target framework", "It contains the program's statements",
                                     "It can enable implicit usings and nullable warnings", "It is regenerated on every build"],
                         "answer": [0, 2],
                         "explain": "The project file holds settings such as TargetFramework, ImplicitUsings and Nullable. Code lives in .cs files; bin/ and obj/ are what gets regenerated."},
                        {"type": "fill", "q": "To pass the arguments `x y` to your program with the CLI you run `dotnet run ___ x y`.",
                         "answer": "--",
                         "explain": "Everything after `--` is passed to your program instead of being interpreted by dotnet."},
                        {"type": "debug", "q": "Why does this program not compile?", "code": 'Console.WriteLine("Hi");\nconsole.WriteLine("Bye");',
                         "answer": "`console` must be written `Console`; C# is case-sensitive.",
                         "explain": "The compiler reports CS0103: The name 'console' does not exist in the current context."},
                        {"type": "short", "q": "Explain in one or two sentences the difference between C# and .NET.",
                         "answer": "C# is a programming language; .NET is the platform (runtime, base class library and tools) on which C# programs run.",
                         "explain": "Other languages such as F# also target .NET, and the same libraries are available to all of them."},
                        {"type": "mcq", "q": "What is the type returned by `Console.ReadLine()`?",
                         "options": ["string", "string?", "char", "int"], "answer": 1,
                         "explain": "It returns `string?` because it returns null when no more input is available."},
                        {"type": "truefalse", "q": "A project may contain top-level statements in several files.", "answer": False,
                         "explain": "Only one file of a project may contain top-level statements; it becomes the program's entry point."},
                    ],
                },
                {
                    "title": "Assignment: Personal Introduction Card",
                    "minutes": 60,
                    "body": r'''## Learning objectives

- Build a complete console program that reads input and prints formatted output.
- Use string interpolation with alignment.

Read the brief and requirements, write your program, then compare it with the reference solution.

Alignment in interpolation: `{value,10}` right-aligns `value` in a field 10 characters wide, `{value,-10}`
left-aligns it. You will use this formatting throughout the course.
''',
                    "assignment": {
                        "title": "Personal Introduction Card",
                        "brief": "Write a console program that asks for a name, a city and a learning goal and prints them as a framed card. A training centre uses such cards on its welcome screen, so the frame must line up exactly.",
                        "requirements": [
                            "Prompt for `Name: `, `City: ` and `Goal: ` with `Console.Write` and read each answer with `Console.ReadLine()`.",
                            "Treat a missing answer (null) as an empty string using `?? \"\"`.",
                            "Print an empty line after the prompts, then a border of 37 asterisks.",
                            "Print one line per field in the form `* Name:  Ada ... *`: the label left-aligned in 6 characters, one space, the value left-aligned in 26 characters, then ` *`.",
                            "Finish with the same 37-asterisk border.",
                            "Use string interpolation with alignment, not manually typed spaces.",
                        ],
                        "rubric": [("Program compiles and runs without warnings or errors", 20),
                                   ("Prompts and input reading as specified, null handled", 20),
                                   ("Card layout exactly as specified (borders and alignment)", 30),
                                   ("Uses interpolation with alignment instead of hard-coded padding", 15),
                                   ("Readable code: meaningful names, comments where useful", 15)],
                        "hints": [
                            "`new string('*', 37)` creates a string of 37 asterisks.",
                            "`$\"* {\"Name:\",-6} {name,-26} *\"` produces one line of the card.",
                            "Test with a long goal (up to 26 characters) to check that the right border stays aligned.",
                        ],
                        "solution": {
                            "name": "Introduction card",
                            "source": r'''// Reads three answers and prints them as a framed card.
Console.Write("Name: ");
string name = Console.ReadLine() ?? "";
Console.Write("City: ");
string city = Console.ReadLine() ?? "";
Console.Write("Goal: ");
string goal = Console.ReadLine() ?? "";

string border = new string('*', 37);

Console.WriteLine();
Console.WriteLine(border);
Console.WriteLine($"* {"Name:",-6} {name,-26} *");
Console.WriteLine($"* {"City:",-6} {city,-26} *");
Console.WriteLine($"* {"Goal:",-6} {goal,-26} *");
Console.WriteLine(border);''',
                            "stdin": "Ada\nLondon\nBecome a .NET developer\n",
                            "output": r'''Name: City: Goal:
*************************************
* Name:  Ada                        *
* City:  London                     *
* Goal:  Become a .NET developer    *
*************************************''',
                            "explain": r'''- `?? ""` replaces a null answer with an empty string, so `name`, `city` and `goal` are plain `string`.
- Each card line is 2 + 6 + 1 + 26 + 2 = 37 characters, the same as the border.
- The first output line shows the three prompts together because the recorded input was not echoed.''',
                        },
                    },
                },
            ],
        },
    ],
}

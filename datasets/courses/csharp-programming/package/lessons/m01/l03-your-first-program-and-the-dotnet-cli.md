## Learning objectives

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

#### Example: Hello world with top-level statements

```csharp
// My first C# program: these statements run from top to bottom.
Console.WriteLine("Hello, C#!");
Console.WriteLine("Welcome to CS-101.");

/* Console.Write does not add a line break,
   so the next output continues on the same line. */
Console.Write("1 + 2 = ");
Console.WriteLine(1 + 2);
```

Expected output:

```text
Hello, C#!
Welcome to CS-101.
1 + 2 = 3
```

- Line 1 is a comment; the compiler ignores it.
- Lines 2-3 print two lines of text.
- The `/* ... */` comment spans two lines.
- `Console.Write("1 + 2 = ")` prints the text without a line break; `Console.WriteLine(1 + 2)` evaluates the
  expression `1 + 2`, prints `3` and ends the line.

#### Example: An explicit Main method with command-line arguments

```csharp
namespace FirstApp;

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
}
```

Expected output:

```text
Hello from Main!
Arguments received: 2
- Ada
- Lovelace
```

- `namespace FirstApp;` (a *file-scoped namespace*) groups the types of this file under the name `FirstApp`.
- `internal class Program` declares a class; `Main` is the **entry point** the runtime calls first.
- `static` means `Main` belongs to the class itself, not to an object; `void` means it returns nothing.
- `string[] args` receives the command-line arguments. This run used `dotnet run -- Ada Lovelace`, so `args`
  holds two strings.
- `args.Length` is the number of elements; `foreach` visits each one (loops are covered in module 3).
- A file with an explicit `Main` must not also contain top-level statements.

#### Example: Reading a line of input

```csharp
Console.Write("What is your name? ");
string? name = Console.ReadLine();

Console.Write("Which city do you live in? ");
string? city = Console.ReadLine();

Console.WriteLine();
Console.WriteLine($"Nice to meet you, {name} from {city}!");
Console.WriteLine($"Your name has {name?.Length ?? 0} characters.");
```

Input used for this run:

```text
Grace
Arlington
```

Expected output:

```text
What is your name? Which city do you live in?
Nice to meet you, Grace from Arlington!
Your name has 5 characters.
```

- `Console.Write` shows a prompt and leaves the cursor on the same line.
- `Console.ReadLine()` waits for a line of input and returns it without the line break. Its type is `string?`
  because it returns `null` at the end of the input.
- In this recorded run the input came from a file, so the typed text is not echoed: both prompts appear on one line.
  When you type at the keyboard you will see your input after each prompt.
- `Console.WriteLine()` with no argument ends that line.
- `name?.Length ?? 0` reads `Length` only when `name` is not null, otherwise uses `0` (operators `?.` and `??`
  are explained in module 2).

#### Example: A compile error: missing semicolon

```csharp
Console.WriteLine("Missing semicolon")
```

Expected output:

```text
Program.cs(1,39): error CS1002: ; expected
```

- The statement has no `;` at the end, so the compiler reports **CS1002** at line 1, column 39 (just after the
  closing parenthesis) and no program is produced.
- Add the semicolon and build again. The exact text may also include the project file name in brackets, for
  example `[HelloApp.csproj]`.

## Common mistakes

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

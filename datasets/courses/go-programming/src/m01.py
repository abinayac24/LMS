from h import ex, lesson, q, quiz_lesson, assignment_lesson, module

L1 = lesson("Welcome to Go: Course Overview and Prerequisites", 30, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what Go is, who created it and what problems it was designed to solve,
- describe where Go is used in industry today,
- list the prerequisites for this course and how the modules are organised,
- explain how lessons, practice sections, quizzes and assignments fit together.

## What is Go?

Go (often called *Golang* because of its old web address, golang.org) is an open-source programming language
created at Google in 2007 by Robert Griesemer, Rob Pike and Ken Thompson and released publicly in 2009. Version
1.0 arrived in 2012 together with the **Go 1 compatibility promise**: a program written for Go 1.0 still
compiles with today's toolchain. That promise is one of the reasons companies trust Go for long-lived systems.

The designers were frustrated by three things in large code bases at Google:

1. **Slow builds.** Big C++ programs took a very long time to compile. Go compiles a large project in seconds
   because of its simple dependency model: every file lists exactly what it imports, and unused imports are errors.
2. **Complexity.** Languages had grown huge feature sets. Go deliberately keeps the language small: there are
   only 25 keywords, one loop statement (`for`), no inheritance and no exceptions.
3. **Concurrency.** Servers handle thousands of requests at the same time. Go has concurrency built into the
   language through **goroutines** (very cheap threads managed by the Go runtime) and **channels** (typed pipes
   between goroutines).

## Key characteristics

| Characteristic | What it means for you |
|---|---|
| Statically typed | Type errors are found by the compiler before the program runs. |
| Compiled to native code | `go build` produces a single executable with no runtime to install. |
| Garbage collected | You do not free memory yourself; the runtime reclaims unused memory. |
| Built-in concurrency | `go f()` starts a goroutine; channels let goroutines communicate safely. |
| Rich standard library | HTTP servers, JSON, cryptography, testing and more ship with Go. |
| Opinionated tooling | `gofmt` formats code one way; `go vet` finds suspicious code; `go test` runs tests. |
| Cross-compilation | Build a Linux binary on Windows by setting `GOOS=linux`. |

## Where Go is used

Go is the language of cloud infrastructure: Docker, Kubernetes, Terraform, Prometheus and etcd are written
in Go. Companies use it for web APIs, microservices, command-line tools, networking software, DevOps tooling and
data pipelines. Job descriptions for "backend engineer", "platform engineer" and "site reliability engineer"
frequently list Go.

Go is a less natural fit for graphical desktop applications, mobile apps or machine-learning research, where other
ecosystems are stronger. Knowing where a tool shines is part of being a professional.

## Prerequisites

You need:

- a computer running Windows 10/11, macOS 12 or later, or a recent Linux distribution,
- permission to install software (or a machine where Go is already installed),
- a text editor; we recommend Visual Studio Code with the official Go extension (Lesson 2),
- basic command-line skills: opening a terminal, changing directory with `cd`, listing files.

Previous programming experience is helpful but not required. If you know another language, pay special attention
to the "Common mistakes" parts, which point out where Go differs from Python, Java or JavaScript.

## How this course is organised

The course has 18 modules. Modules 1-5 cover the fundamentals (syntax, types, control flow, functions,
collections). Modules 6-10 cover structuring programs (structs, methods, interfaces, pointers, errors, packages).
Modules 11-14 cover concurrency, files, JSON and HTTP. Modules 15-16 cover testing and real-world projects,
module 17 is the capstone (a concurrent URL-shortener REST API) and module 18 is the final assessment.

Every module follows the same rhythm:

- **Concepts** lessons explain one topic at a time. Each contains complete example programs with their exact
  output. Type them in yourself: typing code builds memory far better than reading it.
- **Practice** gives exercises at three levels plus a debugging task. Try them before reading the solutions.
- **Assessment** has a quiz (with an answer key at the end) and an assignment marked against a 100-point rubric.

## How to study effectively

- Run every example, then change it: alter a value, remove a line, and predict what happens before you run it.
- Read compiler errors carefully. Go's messages name the file, line and column, and are usually precise.
- Keep a "mistakes log": every time something surprises you, write down why.
- Do not skip the practice sections. Programming is a skill, not a set of facts.

## Common mistakes

- **Searching for "go" instead of "golang".** The word "go" is too common; search for "golang slices" or use
  the official documentation at go.dev.
- **Expecting Go to behave like an object-oriented language with classes.** Go has types and methods but no
  classes or inheritance; you will learn composition and interfaces instead.
- **Copying code without running it.** Every example in this course was run; you only learn by running it yourself.
""", link_keys=("faq", "tour", "v_fcc_beginner"))

L2 = lesson("Installing Go and Setting Up Your Toolchain", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- install Go with the official installer on Windows, macOS or Linux,
- verify the installation with `go version` and `go env`,
- explain the difference between the old GOPATH workspace and Go modules,
- configure Visual Studio Code with the official Go extension,
- create a module with `go mod init`.

## Downloading Go

Always download Go from the official site **go.dev/dl**. It provides an installer for each operating system.
Avoid random third-party bundles; they may be outdated or modified.

### Windows

1. Download the `.msi` file for your architecture (most PCs: `windows-amd64`; Snapdragon laptops: `windows-arm64`).
2. Run it and accept the defaults. Go is installed under `C:\Program Files\Go`, and the installer adds
   `C:\Program Files\Go\bin` to your `PATH`.
3. **Close and reopen** every terminal (PowerShell, Command Prompt, VS Code) so it picks up the new `PATH`.

### macOS

1. Download the `.pkg` file (`darwin-arm64` for Apple Silicon M1/M2/M3, `darwin-amd64` for Intel Macs).
2. Open it and follow the installer. Go goes to `/usr/local/go`, and `/usr/local/go/bin` is added to your `PATH`.
3. Open a new Terminal window.

### Linux

1. Download the `.tar.gz` archive (usually `linux-amd64`).
2. Remove any previous installation and extract the archive into `/usr/local`:

```text
sudo rm -rf /usr/local/go
sudo tar -C /usr/local -xzf go1.22.x.linux-amd64.tar.gz
```

3. Add Go to your `PATH` by appending this line to `~/.profile` (or `~/.bashrc`/`~/.zshrc`), then open a new shell:

```text
export PATH=$PATH:/usr/local/go/bin
```

Distribution packages (`apt install golang`) often lag several versions behind, so the official archive is preferred.

## Verifying the installation

```text
$ go version
go version go1.22.5 linux/amd64
```

Your version number and platform will differ. If you see "command not found" or "'go' is not recognized",
your `PATH` is not set: reopen the terminal, and on Linux check the `export` line.

`go env` prints the toolchain's configuration. Useful variables:

| Variable | Meaning |
|---|---|
| `GOROOT` | Where Go itself is installed. You almost never change it. |
| `GOPATH` | A per-user directory (default `~/go` or `%USERPROFILE%\go`) holding the module download cache and installed tools. |
| `GOBIN` | Where `go install` puts executables (default `$GOPATH/bin`). Add it to `PATH` to run installed tools. |
| `GOOS`, `GOARCH` | Target operating system and CPU for builds. |
| `GOPROXY` | Where modules are downloaded from (default `proxy.golang.org`). |

## GOPATH versus modules

Before Go 1.11 every project had to live inside one workspace directory, `$GOPATH/src/...`, and there was no
built-in way to record which versions of dependencies a project used. That is the **GOPATH mode** you may still
see in old blog posts.

Since Go 1.11 (and by default since 1.16) Go uses **modules**. A module is a directory tree with a `go.mod` file
at its root. It can live **anywhere** on your disk. `go.mod` names the module and records its Go version and
dependencies; `go.sum` records cryptographic checksums of those dependencies.

| | GOPATH mode (legacy) | Modules (current) |
|---|---|---|
| Project location | must be under `$GOPATH/src` | anywhere |
| Dependency versions | not recorded | recorded in `go.mod` |
| Reproducible builds | no | yes (`go.sum`) |
| Use today? | only for maintaining very old code | always |

GOPATH still exists as a cache location, but you no longer put your code there.

## Creating your first module

```text
mkdir hello
cd hello
go mod init example.com/hello
```

The argument is the **module path**. For code you will publish, use its repository location
(for example `github.com/yourname/hello`); for local experiments any name such as `example` works. The command
writes `go.mod`:

```text
module example.com/hello

go 1.22
```

## Visual Studio Code setup

1. Install VS Code from code.visualstudio.com.
2. Open the Extensions view, search for **Go** and install the extension published by the **Go Team at Google**.
3. Open your `hello` folder. When the extension asks to install tools (notably `gopls`, the Go language
   server, and `dlv`, the debugger), accept. You can also run the command "Go: Install/Update Tools".
4. You now get autocompletion, inline errors, go-to-definition, formatting on save and debugging.

Other good editors: GoLand (JetBrains, commercial), Vim/Neovim and Emacs with `gopls`.

## Common mistakes

- **Not reopening the terminal after installation**, so `go` is not found.
- **Installing an old distribution package** on Linux and then wondering why newer features do not compile.
- **Creating code inside `$GOPATH/src` and following GOPATH-era tutorials.** Use modules.
- **Forgetting `go mod init`.** Without `go.mod`, commands such as `go build` in a multi-file project fail with
  "go: cannot find main module".
- **Two Go installations on `PATH`.** `go version` shows which one wins; remove the other.
""", link_keys=("install", "vscode", "using_modules", "gopath", "cmd_go"))

L3 = lesson("Your First Go Program and the go Command", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- write, run and build a Go program,
- explain every line of a minimal program: `package`, `import`, `func main`,
- print text with `fmt.Println`, `fmt.Print` and `fmt.Printf`,
- use `go run`, `go build`, `go fmt` and `go vet`,
- run the downloadable examples of this course.

## Anatomy of a Go program

Every Go source file starts with a **package clause**. An executable program must have a package named `main`
containing a function named `main`; that function is where execution begins. Code from other packages is brought
in with `import`. The examples below are complete programs: save one as `main.go` in your module folder.

## Running and building

| Command | What it does |
|---|---|
| `go run main.go` | Compiles to a temporary location and runs immediately. Best while learning. |
| `go run .` | Same, for all files of the package in the current directory. |
| `go build` | Produces an executable (`hello` or `hello.exe`) in the current directory. |
| `go fmt ./...` | Rewrites files in the standard format (tabs, spacing, alignment). |
| `go vet ./...` | Reports suspicious code, for example a `Printf` verb that does not match its argument. |

Go has no warnings: problems are either errors or fine. Two rules surprise beginners: an **unused import** and
an **unused local variable** are both compile errors. This keeps code clean.

## Printing with the fmt package

`fmt.Println` prints its arguments separated by spaces and ends with a newline. `fmt.Print` adds spaces only
between operands when neither is a string, and adds no newline. `fmt.Printf` takes a **format string** with
**verbs** such as `%d` (integer), `%s` (string), `%f` (float), `%v` (any value in default format), `%T` (the type)
and `%q` (quoted string). Width and precision go between `%` and the verb: `%6.2f` means width 6, 2 decimals.

## Running the course examples

Each module's last lesson has a downloadable text file with every example of the module. To run one:

1. Create a folder and run `go mod init example` in it (once).
2. Copy one example into `main.go` (replace the previous content).
3. Run `go run main.go` and compare with the expected output shown in the lesson.
""", code=[
    ex("Hello, Go", r"""
package main

import "fmt"

func main() {
    fmt.Println("Hello, Go!")
    fmt.Println("Go was released in", 2009)
}
""", r"""
Hello, Go!
Go was released in 2009
""", r"""
- `package main` declares that this file belongs to the executable package `main`.
- `import "fmt"` loads the standard formatting package. The import path is a string.
- `func main()` takes no arguments and returns nothing. The program exits when `main` returns.
- `fmt.Println("Hello, Go!")` calls the exported function `Println` of package `fmt`. Exported names start
  with a capital letter.
- The second call prints two operands, a string and an integer, separated by a space.
"""),
    ex("Formatted output with Printf", r"""
package main

import "fmt"

func main() {
    name := "Asha"
    age := 21
    gpa := 3.456

    fmt.Printf("Name: %s, age: %d\n", name, age)
    fmt.Printf("GPA (2 decimals): %.2f\n", gpa)
    fmt.Printf("Padded: [%6d] [%-6s] [%8.3f]\n", age, name, gpa)
    fmt.Printf("Types: %T %T %T\n", name, age, gpa)
    fmt.Printf("Quoted: %q, any value: %v\n", name, []int{1, 2, 3})
    fmt.Print("Print ", "adds no newline", "\n")
    fmt.Println("Println", "adds spaces", 3, "and a newline")
}
""", r"""
Name: Asha, age: 21
GPA (2 decimals): 3.46
Padded: [    21] [Asha  ] [   3.456]
Types: string int float64
Quoted: "Asha", any value: [1 2 3]
Print adds no newline
Println adds spaces 3 and a newline
""", r"""
- `name := "Asha"` is a short variable declaration; the type (`string`) is inferred. Module 2 covers this in depth.
- `%s` formats a string, `%d` an integer, and `\n` is a newline (Printf never adds one itself).
- `%.2f` rounds 3.456 to two decimals: `3.46`.
- `%6d` right-aligns 21 in 6 columns; `%-6s` left-aligns "Asha" in 6 columns; `%8.3f` uses 8 columns with 3 decimals.
- `%T` prints the type: untyped literals default to `string`, `int` and `float64`.
- `%q` adds double quotes; `%v` prints a slice as `[1 2 3]`.
- `fmt.Print` with only string operands adds no spaces, so the strings are joined exactly as written.
"""),
], after=r"""
## What happens when you get it wrong

Delete the `"fmt"` import from the first example and run it. The compiler answers with something like
`undefined: fmt`. Now add `import "os"` without using it: `"os" imported and not used`. Declare `x := 5` without
using it: `declared and not used: x`. Each message gives `main.go:LINE:COLUMN`. Learning to read these quickly is
a core skill.

## Common mistakes

- **Opening brace on the next line.** `func main()` followed by `{` on a new line fails, because Go inserts a
  semicolon automatically at the end of the first line. Always keep `{` on the same line.
- **Single quotes for strings.** `'hello'` is a rune (character) literal and fails for more than one character.
  Use double quotes.
- **Forgetting `\n` with Printf**, so the next output continues on the same line.
- **Wrong verb**: `%d` with a string prints `%!d(string=Asha)`. `go vet` catches this.
- **Package name other than `main`** for a program: `go run` refuses with "package ... is not a main package".
""", link_keys=("start", "fmt", "code", "v_nana"))

P1 = lesson("Hands-on Practice: First Programs", 45, r"""
## Learning objectives

- practise creating modules and running programs,
- use Println and Printf verbs confidently,
- read and fix the most common beginner compiler errors.

## Exercises

### Beginner 1: Business card
Print a three-line business card with your name, role and email, each on its own line, using `fmt.Println`.

### Beginner 2: Aligned table
Use `fmt.Printf` with widths to print this aligned table of three products (name left-aligned in 10 columns,
price right-aligned in 8 columns with two decimals):

```text
Pen           1.50
Notebook      3.25
Backpack     24.99
```

### Intermediate: Receipt totals
Print the same three products, then a line `Total` with the sum of the prices, aligned in the same columns.

### Advanced: Build and cross-compile
Build the receipt program into an executable with `go build -o receipt`. Then build a Linux binary from any
operating system by setting environment variables: `GOOS=linux GOARCH=amd64 go build -o receipt-linux`
(PowerShell: `$env:GOOS="linux"; $env:GOARCH="amd64"; go build -o receipt-linux`). Explain in one sentence why
you cannot run `receipt-linux` directly on Windows.

### Debugging exercise
This program does not compile. Find the three errors before reading the solution.

```go
package main

import (
    "fmt"
    "os"
)

func main()
{
    message := 'Welcome'
    fmt.Println("Hello")
}
```

### Real-world scenario
Your team lead asks for a tiny tool that prints a deployment banner: service name, version and environment in a
box of `=` characters. Write it with constants for the three values (you will learn `const` properly in Module 2;
for now `name := "orders"` is fine).

## Solutions
""", code=[
    ex("Solution: aligned receipt with total", r"""
package main

import "fmt"

func main() {
    fmt.Printf("%-10s%8.2f\n", "Pen", 1.50)
    fmt.Printf("%-10s%8.2f\n", "Notebook", 3.25)
    fmt.Printf("%-10s%8.2f\n", "Backpack", 24.99)
    total := 1.50 + 3.25 + 24.99
    fmt.Printf("%-10s%8.2f\n", "Total", total)
}
""", r"""
Pen           1.50
Notebook      3.25
Backpack     24.99
Total        29.74
""", r"""
`%-10s` pads the name on the right to 10 characters and `%8.2f` right-aligns the price in 8 characters with two
decimals, so every line has the same width. The total is computed with floating-point arithmetic; Module 2 explains
why money is often stored as integer cents in real systems.
"""),
    ex("Solution: deployment banner", r"""
package main

import "fmt"

func main() {
    service := "orders"
    version := "1.4.2"
    env := "staging"

    line := "=============================="
    fmt.Println(line)
    fmt.Printf("= %-26s =\n", "service: "+service)
    fmt.Printf("= %-26s =\n", "version: "+version)
    fmt.Printf("= %-26s =\n", "env:     "+env)
    fmt.Println(line)
}
""", r"""
==============================
= service: orders            =
= version: 1.4.2             =
= env:     staging           =
==============================
""", r"""
The box is 30 characters wide: `= ` (2) + 26 padded characters + ` =` (2). The `+` operator concatenates strings
before formatting.
"""),
], after=r"""
### Debugging solution

1. The `{` after `func main()` must be on the same line; otherwise Go inserts a semicolon and reports
   "syntax error: unexpected semicolon or newline before {".
2. `'Welcome'` is not a valid rune literal (more than one character). Use `"Welcome"`.
3. `os` is imported but not used, and `message` is declared but not used: both are compile errors. Remove the
   import and print `message` (or remove it).

### Advanced answer
An executable contains machine code and a file format for one operating system. Windows expects the PE format;
`receipt-linux` is an ELF binary that only a Linux kernel can load.
""", link_keys=("tour",))

QZ = quiz_lesson("Quiz: Getting Started with Go", r"""
- check your understanding of Go's design goals, installation, modules and the go command.
""", [
    q("mcq", "Which function is the entry point of an executable Go program?", 1,
      "Execution starts in `func main()` of package `main`. `init` functions run before main but are not the entry point.",
      options=["init() in any package", "main() in package main", "Main() in package app", "start() in package main"]),
    q("truefalse", "An unused local variable is only a warning in Go.", False,
      "It is a compile error (`declared and not used`). Go has no warnings."),
    q("multi", "Which statements about Go modules are true?", [0, 2, 3],
      "A module may live anywhere, is defined by go.mod and go.sum records checksums. GOPATH/src is the legacy layout.",
      options=["A module is defined by a go.mod file at its root", "A module must be inside $GOPATH/src",
               "go.sum stores checksums of dependencies", "go mod init creates go.mod"]),
    q("output", "What does this program print?", "x=  7|",
      "`%3d` right-aligns 7 in three columns (two spaces then 7) and the format adds `|` with no newline issues.",
      code='package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Printf("x=%3d|\\n", 7)\n}'),
    q("fill", "The command that rewrites Go files in the standard layout is `go ____`.", "fmt",
      "`go fmt` (which runs gofmt) formats code; the community expects every file to be gofmt-formatted."),
    q("debug", "Why does this fail to compile?", "The opening brace must be on the same line as `func main()`.",
      "Automatic semicolon insertion ends the line after `)`, leaving a stray `{`.",
      code='package main\n\nimport "fmt"\n\nfunc main()\n{\n\tfmt.Println("hi")\n}'),
    q("mcq", "Which environment variable selects the target operating system for go build?", 2,
      "`GOOS` (with `GOARCH` for the CPU) controls cross-compilation.",
      options=["GOROOT", "GOPATH", "GOOS", "GOBIN"]),
    q("short", "Name two reasons the Go designers kept the language small.", "Faster compilation and readability/maintainability of large code bases.",
      "A small language is easier to learn, read and tool; together with explicit imports it keeps builds fast."),
    q("truefalse", "`fmt.Println(\"a\", 1)` prints `a 1` followed by a newline.", True,
      "Println separates operands by spaces and appends a newline."),
    q("mcq", "Which tool reports a Printf verb that does not match its argument?", 3,
      "`go vet` performs such static checks.", options=["go run", "go build", "go fmt", "go vet"]),
])

AS = assignment_lesson("Assignment: Personal Profile Printer", r"""
- apply module creation, printing and formatting to a small complete program.
""", {
    "title": "Personal profile printer",
    "brief": "Write a program that prints a formatted profile card for a student and a summary table of three course scores with their average.",
    "requirements": [
        "Create a module with `go mod init` and a `main.go` in package main.",
        "Print a header line with the student's name and id using Printf.",
        "Print a table of three courses: course name left-aligned in 12 columns, score right-aligned in 5 columns.",
        "Compute and print the average score with one decimal place.",
        "Code must be gofmt-formatted and pass `go vet` with no findings.",
    ],
    "rubric": [("Program compiles and runs", 20), ("Correct header and table formatting", 30),
               ("Correct average with one decimal", 20), ("Readable code, gofmt-formatted, vet-clean", 20),
               ("Brief README note on how to run it", 10)],
    "hints": ["Use `%-12s%5d` for each table row.", "Convert integers to float64 before dividing: `float64(total) / 3`."],
    "solution": ex("Profile printer", r"""
package main

import "fmt"

func main() {
    name := "Ravi Kumar"
    id := "S1024"
    fmt.Printf("Student: %s (%s)\n", name, id)
    fmt.Println("-----------------")
    fmt.Printf("%-12s%5d\n", "Go", 88)
    fmt.Printf("%-12s%5d\n", "Databases", 75)
    fmt.Printf("%-12s%5d\n", "Networks", 92)
    total := 88 + 75 + 92
    fmt.Println("-----------------")
    fmt.Printf("%-12s%5.1f\n", "Average", float64(total)/3)
}
""", r"""
Student: Ravi Kumar (S1024)
-----------------
Go             88
Databases      75
Networks       92
-----------------
Average      85.0
""", "The total is 255; 255 / 3 = 85.0. `float64(total)` converts before dividing so the result keeps decimals."),
})

MODULE = module("Getting Started with Go",
    "Course overview, installing the Go toolchain on Windows, macOS and Linux, modules versus GOPATH, VS Code setup and your first programs.",
    [L1, L2, L3], [P1], [QZ, AS], concepts_title="Getting Started")

from h import C, Q, L, S, M
import links as K

L1 = L("Welcome to Swift and How This Course Works", 30, r'''
## Learning objectives

By the end of this lesson you will be able to:

- describe what Swift is, who maintains it and where it runs,
- separate the Swift *language* from Apple's app frameworks (SwiftUI, UIKit),
- explain what you can do on Windows and Linux and what needs a Mac,
- find your way around the modules, examples, quizzes and assignments of this course.

## What Swift is

Swift is a general-purpose, compiled programming language. Apple introduced it in 2014 as a modern successor to Objective-C, and in 2015 the compiler, the standard library and the core libraries were released as open source. Today the language is developed in the open on Swift.org, with official toolchains for macOS, Linux and Windows.

Swift was designed around three goals that you will meet again and again in this course:

| Goal | What it means in practice |
|------|---------------------------|
| **Safety** | Variables must be initialised before use, array indexes are checked, integer overflow stops the program instead of silently wrapping, and "no value" is expressed with *optionals* instead of null pointers. |
| **Speed** | Code is compiled ahead of time to native machine code. Value types (structs, enums) avoid heap allocation in many cases. |
| **Expressiveness** | Type inference, closures, generics, protocols and pattern matching let you write short code that still says exactly what it means. |

## The language versus the Apple frameworks

People often use "Swift" to mean "building iPhone apps". It helps to separate the layers:

| Layer | Examples | Where it runs |
|-------|----------|---------------|
| The Swift language and standard library | `Int`, `String`, `Array`, `Dictionary`, optionals, protocols, generics, `async`/`await` | macOS, Linux, Windows |
| Foundation | string utilities, number formatting, JSON encoding, files | macOS, and Linux/Windows through the open-source swift-corelibs-foundation |
| Apple UI frameworks | SwiftUI, UIKit, AppKit | Apple platforms only, built with Xcode on a Mac |

This course teaches the first two layers in depth, because they are the same on every operating system. Almost every example in modules 1 to 15 and the projects at the end are command-line programs that you can compile and run on Windows, Linux or a Mac.

**Important requirement:** building iOS or macOS apps with SwiftUI, running them in the iOS Simulator and publishing them on the App Store require a Mac with Xcode installed. Xcode is Apple's development environment and is available only for macOS. Apple's Xcode support page (linked below) lists the macOS version each Xcode release needs. Module 16 introduces SwiftUI and iOS development and marks every example that needs a Mac with the reason, so you can read and understand them even if you do not have one.

## Where Swift is used

- **Apps for Apple platforms:** iPhone, iPad, Mac, Apple Watch and Apple TV apps.
- **Server-side software:** web services and APIs that run on Linux.
- **Command-line tools:** build tools, scripts, data converters.
- **Systems work:** the language has growing support for low-level and embedded targets.

## Prerequisites

You do not need previous Swift experience. You will get the most out of the course if you:

- can use a terminal (open it, change directory with `cd`, run a command),
- can install software on your computer,
- know what a variable, a condition and a loop are in *some* language. If you have never programmed, go slowly through modules 2 to 6 and do every practice exercise.

## How the course is organised

The course has 18 modules that move from beginner to advanced and finish with practical projects:

| Modules | Level | Topics |
|---------|-------|--------|
| 1 - 5 | Beginner | setup, variables and types, operators and strings, optionals, conditions and loops |
| 6 - 8 | Beginner to intermediate | functions, closures, arrays, sets, dictionaries |
| 9 - 12 | Intermediate | structures, classes, enumerations, protocols, extensions, generics |
| 13 - 15 | Advanced | error handling, memory management and ARC, concurrency |
| 16 | Apple platforms | SwiftUI, iOS development basics, testing |
| 17 - 18 | Practical and industry readiness | real-world projects, capstone project, final assessment |

Every module has three sections:

1. **Concepts**: two to four lessons with explanations, complete example programs, their exact output and a line-by-line explanation.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging exercise and a real-world scenario, with solutions.
3. **Assessment**: a quiz with an answer key and an assignment with a rubric and a reference solution.

Each module also offers a downloadable text file with every example of the module. Lesson 3 of this module shows how to run them.

## A first look at Swift

Here is a complete Swift program. You will run it yourself in lesson 3.

```swift
print("Hello, Swift!")
```

There is no `main` function, no class and no semicolon. In a file called `main.swift`, statements at the top level are the program's entry point and run from top to bottom.

## Common mistakes

- **Thinking you need a Mac to learn Swift.** You need a Mac for Apple app development, not for the language. Windows and Linux are fully supported for language work.
- **Starting with SwiftUI before the language.** SwiftUI code is built from closures, protocols, generics and property wrappers. Learning those first (modules 6 to 12) makes SwiftUI far easier to understand.
- **Copying old tutorials without checking the Swift version.** Swift changed a lot between versions 1 and 5 (for example string APIs and error handling). Prefer the official documentation linked in each lesson.

## Key points

- Swift is a safe, fast, open-source compiled language that runs on macOS, Linux and Windows.
- The language and standard library are the same everywhere; SwiftUI and UIKit need a Mac with Xcode.
- Every module has concepts, practice and an assessment, plus a downloadable source-code file.
''', code=[
    C("Hello, Swift", r'''
print("Hello, Swift!")
print("Swift runs on macOS, Linux and Windows.")
''', r'''
Hello, Swift!
Swift runs on macOS, Linux and Windows.
''', r'''
- `print(...)` writes its argument to standard output and then a newline.
- The two statements run from top to bottom because they are top-level code in `main.swift`.
- Text in double quotes is a `String` literal.
'''),
], links=[K.SWIFT_DOCS, K.TOUR, K.XCODE, K.XCODE_SUPPORT, K.VID_FCC])

L2 = L("Installing the Swift Toolchain on Windows, macOS and Linux", 40, r'''
## Learning objectives

By the end of this lesson you will be able to:

- install the official Swift toolchain on Windows, macOS or Linux,
- check the installation from a terminal,
- choose an editor with Swift support,
- explain what a toolchain contains and why the examples in this course target Swift 5.10.

## What a toolchain is

A *toolchain* is the set of programs you need to turn Swift source code into a running program:

| Tool | Command | Purpose |
|------|---------|---------|
| Compiler | `swiftc` | compiles one or more `.swift` files into an executable |
| Driver | `swift` | runs a file directly (`swift main.swift`), starts the REPL, runs package commands |
| Package manager | `swift package`, `swift build`, `swift run`, `swift test` | creates and builds projects with dependencies |
| Debugger | `lldb` | steps through a running program |
| Language server | `sourcekit-lsp` | gives editors completion and error highlighting |

Install toolchains only from the official sources: Swift.org for Windows and Linux, Apple (or Swift.org) for macOS. Unofficial bundles are often outdated or modified.

## Windows

Swift.org documents installation through the Windows Package Manager (WinGet) in two steps:

1. Install the Windows platform dependencies: the Visual Studio C++ build tools and a Windows SDK. Swift on Windows uses them to link programs. The exact `winget` command, with its list of Visual Studio components, is on the Swift.org Windows page; copy it from there so the component names match the current release.
2. Install the toolchain itself:

```text
winget install --id Swift.Toolchain -e --source winget
```

The same page also offers a manual `.exe` installer for x86_64 and arm64 computers. After installing, **open a new terminal** (PowerShell or Command Prompt) so the updated `PATH` is picked up.

## macOS

On a Mac you have two options:

- **Xcode**, from the Mac App Store or Apple's developer site. It contains the Swift toolchain, the iOS Simulator, SwiftUI previews and everything needed for Apple app development. You will need it for module 16.
- **The Swift.org toolchain**, installed with the `swiftly` tool described on the Swift.org macOS page, if you only want command-line Swift.

After installing Xcode, open it once so it can finish installing its components.

## Linux

Swift.org recommends **swiftly**, an installer that manages toolchains and their dependencies and can switch between versions. The Swift.org Linux page shows a short shell command that downloads swiftly for your processor and runs `swiftly init`. Copy it from the page rather than from a blog post. Official Docker images (`swift:<version>`) are another option; the examples in this course were prepared for the `swift:5.10-jammy` image, which is Swift 5.10 on Ubuntu 22.04.

## Checking the installation

On every system, open a new terminal and run:

```text
swift --version
```

You should see a line that starts with `Swift version` followed by the version number and the target platform. If the command is not found, the toolchain's folder is not on your `PATH`: close and reopen the terminal, then re-read the installer's instructions.

## Which version does this course use?

The examples were written for **Swift 5.10**. Newer toolchains (Swift 6 and later) still compile Swift 5 code: their compiler has a Swift 5 language mode, which `swiftc` uses unless you request Swift 6 mode with `-swift-version 6`. The Swift 6 language mode adds stricter compile-time checks for data races, which module 15 discusses. If a newer compiler prints a warning that this course does not mention, read it: it usually points to a more modern alternative.

## Editors

- **Visual Studio Code** with the Swift extension (linked from the Swift.org install pages) works on Windows, macOS and Linux. It gives completion, error highlighting, debugging and test support through `sourcekit-lsp`.
- **Xcode** on macOS is required for app development and works well for command-line tools too.
- Any editor that supports the Language Server Protocol can use `sourcekit-lsp`.

## Your first package (optional)

The Swift Package Manager can create a project folder for you:

```text
mkdir Greeter
cd Greeter
swift package init --name Greeter --type executable
swift run Greeter
```

This creates `Package.swift` (the project description) and a `Sources` folder with the program's code. `swift run` builds and runs it. For the single-file examples in this course a package is not necessary: lesson 3 shows the quicker way. Module 16 uses a package to run unit tests.

## Common mistakes

- **Reusing an old terminal.** Installers change `PATH`, but already-open terminals keep the old value. Open a new one.
- **Skipping the Windows dependencies.** Without the Visual Studio build tools, `swiftc` cannot link programs and reports missing linker or Windows SDK files.
- **Mixing toolchains.** Having several Swift versions installed is fine with swiftly, but make sure `swift --version` shows the one you expect.
- **Expecting SwiftUI to compile on Linux or Windows.** It will not: `import SwiftUI` fails there. That is a platform limit, not an installation problem.
''', code=[
    C("Checking which platform the program was compiled for", r'''
#if os(Linux)
let system = "Linux"
#elseif os(Windows)
let system = "Windows"
#elseif os(macOS)
let system = "macOS"
#else
let system = "another platform"
#endif

#if swift(>=5.10)
let modern = true
#else
let modern = false
#endif

print("Compiled for: \(system)")
print("Swift 5.10 or newer: \(modern)")
''', r'''
Compiled for: Linux
Swift 5.10 or newer: true
''', r'''
- `#if os(Linux)` ... `#endif` is *conditional compilation*: the compiler keeps only the branch that matches the platform it is compiling for. Only one `let system` survives, so there is no duplicate declaration.
- `#if swift(>=5.10)` checks the language version of the compiler.
- The output above is from the course's verification environment (Linux, Swift 5.10). On Windows the first line says `Compiled for: Windows`, on a Mac `Compiled for: macOS`.
- `\(system)` inside a string is *string interpolation*: the value is inserted into the text. Lesson 3 explains it.
'''),
], links=[K.INSTALL, K.INSTALL_WIN, K.INSTALL_MAC, K.INSTALL_LINUX, K.XCODE, K.SWIFTPM])

L3 = L("Your First Program and Running the Course Examples", 45, r'''
## Learning objectives

By the end of this lesson you will be able to:

- create, compile and run a single-file Swift program with `swiftc` and with `swift`,
- use `print` with several values, a custom separator and a custom terminator,
- insert values into text with string interpolation,
- write comments,
- read command-line arguments and a line of input,
- run any example from the downloadable module files.

## Step 1: create a file

Make a folder for the course, for example `swift-course`, and inside it a file named **`main.swift`**:

```swift
print("Hello, Swift!")
```

The file name matters. In a file called `main.swift`, top-level statements are allowed and form the program's entry point. In the other files of a multi-file program, only declarations (functions, types, constants) may appear at the top level.

## Step 2: compile and run

You have two options from a terminal opened in that folder.

**Compile, then run** (what this course's verification does):

```text
swiftc main.swift -o hello
./hello
```

On Windows the executable is `hello.exe`; run it with `.\hello.exe`.

**Run directly** (compiles in the background and runs immediately):

```text
swift main.swift
```

Both print `Hello, Swift!`. Use `swiftc` when you want a reusable executable, and `swift main.swift` for quick experiments.

## The anatomy of `print`

`print` accepts any number of values, separated by commas. It writes them separated by a space and ends with a newline. Two named parameters change that:

| Call | Output |
|------|--------|
| `print("a", "b")` | `a b` then a newline |
| `print("a", "b", separator: ", ")` | `a, b` then a newline |
| `print("a", terminator: "")` | `a` with **no** newline |

## String interpolation

Inside a string literal, `\(expression)` evaluates the expression and inserts its text. Any expression works: a constant, arithmetic, a function call.

```swift
let name = "Ada"
print("Hello, \(name)! 2 + 2 = \(2 + 2)")
```

## Comments

```swift
// a single-line comment
/* a block comment
   that spans lines */
/// a documentation comment, shown by editors
```

Swift's block comments can be nested, unlike C's.

## Statements and semicolons

Each statement normally sits on its own line, and no semicolon is needed. Semicolons are only required to put two statements on the same line (`let a = 1; let b = 2`), which is rarely good style.

## Reading input

`readLine()` reads one line from standard input. It returns an *optional* string, because there might be no more input (module 4 explains optionals). For now, use it like this:

```swift
if let line = readLine() {
    print("You typed: \(line)")
}
```

## Command-line arguments

`CommandLine.arguments` is an array of strings. Element 0 is the program's own path; the rest are what you typed after the program name.

## Compiler warnings

`swiftc` prints *warnings* for code that compiles but is probably not what you meant, for example a `var` that is never changed or a value that is never used. Every example in this course compiles without warnings, and you should aim for the same: warnings are often bugs waiting to happen.

## Running the downloadable examples

The last lesson of every module has a file resource **"Module N source code (all examples)"**. It is a text file in which every example is preceded by a header line such as

```text
=== Print with separators and terminators [m01-l03-c1]  ===
```

To run one example:

1. Copy the lines between that header and the next `===` header into a new file named `main.swift` in an empty folder.
2. Run `swift main.swift` (or `swiftc main.swift -o example` and then run `./example`).
3. Compare what you see with the "Expected output" block of the lesson.

If an example lists an *input used for this run*, type that input when the program waits, or pipe it: `echo Ada | swift main.swift`. If it uses arguments, add them after the program: `./example alpha beta`.

## Common mistakes

- **Using top-level statements in a file that is not the main file.** In a multi-file program only `main.swift` may contain statements. Keep the name `main.swift` and you avoid the problem.
- **Using single quotes for strings.** Swift string literals use double quotes only. `'a'` is an error.
- **Forgetting the backslash in interpolation.** `"(name)"` prints the text `(name)`; you need `"\(name)"`.
- **Expecting `readLine()` to show a prompt.** It just waits. Print a prompt first.
''', code=[
    C("Print with separators and terminators", r'''
// print can take several values
print("Swift", "is", "fun")
print("A", "B", "C", separator: "-")
print("No newline here... ", terminator: "")
print("continued on the same line.")

let language = "Swift"
let year = 2014
print("\(language) was introduced in \(year).")
print("Two plus three is \(2 + 3).")
''', r'''
Swift is fun
A-B-C
No newline here... continued on the same line.
Swift was introduced in 2014.
Two plus three is 5.
''', r'''
- Line 2: three values are printed with the default separator, a single space.
- Line 3: `separator: "-"` replaces the spaces between values with hyphens.
- Line 4: `terminator: ""` suppresses the newline, so the next `print` continues on the same line. Note the space at the end of the first string.
- Lines 7-8: `let` declares constants (module 2 explains `let` and `var`).
- Lines 9-10: `\(language)`, `\(year)` and `\(2 + 3)` are replaced by their values.
'''),
    C("Reading a line of input", r'''
print("What is your name?")
if let name = readLine() {
    print("Hello, \(name)!")
    print("Your name has \(name.count) characters.")
}
''', r'''
What is your name?
Hello, Ada!
Your name has 3 characters.
''', r'''
- `readLine()` returns the next line of standard input without its newline, or `nil` at the end of input.
- `if let name = readLine()` runs the block only when a line was read, and gives it the name `name`.
- `name.count` is the number of characters in the string.
- When you run this yourself, type `Ada` and press Enter. The verification run supplied it as input.
''', stdin="Ada\n"),
    C("Command-line arguments", r'''
let args = Array(CommandLine.arguments.dropFirst())
print("You passed \(args.count) argument(s).")
for (index, value) in args.enumerated() {
    print("\(index + 1): \(value)")
}
''', r'''
You passed 2 argument(s).
1: alpha
2: beta
''', r'''
- `CommandLine.arguments[0]` is the program path, so `dropFirst()` removes it; `Array(...)` turns the result back into an array.
- `enumerated()` yields pairs of (position, element); the loop takes them apart into `index` and `value`.
- Run it as `./example alpha beta` (or `swift main.swift alpha beta`).
''', args=["alpha", "beta"]),
], links=[K.GETTING_STARTED, K.BASICS])

P = L("Practice: First Programs, Output and Input", 50, r'''
## Learning objectives

- Practise compiling and running Swift programs.
- Format output with `print`, separators, terminators and interpolation.
- Read input and command-line arguments.
- Find and fix beginner mistakes.

Work through the exercises in order. Try each one before reading the solutions at the end.

## Beginner

**Exercise 1 - Three lines.** Write a program that prints your favourite programming language, the year you started programming and a short goal, each on its own line, using a constant for each value and interpolation. (Any correct program is a solution; compare yours with lesson 3's first example.)

**Exercise 2 - One line, several prints.** Print `1 2 3` using three separate `print` calls (hint: `terminator`), followed by a final newline.

## Intermediate

**Exercise 3 - A receipt line.** A coffee costs 3 and every order adds a packaging fee of 1. With constants for the item name and the quantity, print `Coffee x 2 = 7`, computing the total inside `\( )`.

**Exercise 4 - Echo arguments.** Write a program that prints every command-line argument in upper case on one line separated by `|`. Run it with `./echo swift is fun`; the expected output is `SWIFT|IS|FUN`.

## Advanced

**Exercise 5 - Greeting from input.** Read a name and a city from two lines of input and print `Ada from London says hello.` If either line is missing, print `Missing input.`

## Debugging exercise

This program should print `Total: 12`, but it does not compile. Find the two mistakes before reading the explanation.

```swift
let apples = 5
let pears = 7
print('Total: (apples + pears)')
```

**What is wrong:** (1) Swift strings use double quotes, not single quotes; (2) interpolation needs a backslash, `\(apples + pears)`. Without the backslash the program would print the literal text `(apples + pears)`. Fixed: `print("Total: \(apples + pears)")`.

## Real-world scenario

A support team asks for a tiny command-line tool that prints a ticket header. Given a ticket number and a customer name as arguments, it must print the two lines and a dashed rule as long as the longer of them:

```text
Ticket #4521
Customer: Grace
---------------
```

`Ticket #4521` has 12 characters and `Customer: Grace` has 15, so the rule has 15 dashes. Solution 6 computes this with `String(repeating:count:)` and `max`.

## Solutions
''', code=[
    C("Solution 2: one line from several print calls", r'''
print(1, terminator: " ")
print(2, terminator: " ")
print(3)
''', r'''
1 2 3
''', r'''
- The first two calls end with a space instead of a newline; the last call uses the default newline terminator.
'''),
    C("Solution 3: arithmetic inside interpolation", r'''
let item = "Coffee"
let quantity = 2
print("\(item) x \(quantity) = \(quantity * 3 + 1)")
''', r'''
Coffee x 2 = 7
''', r'''
- The expression `quantity * 3 + 1` is evaluated inside `\( )`; multiplication happens before addition, giving 7.
'''),
    C("Solution 4: echo the arguments in upper case", r'''
let words = CommandLine.arguments.dropFirst().map { $0.uppercased() }
print(words.joined(separator: "|"))
''', r'''
SWIFT|IS|FUN
''', r'''
- `dropFirst()` skips the program path.
- `map { $0.uppercased() }` converts every argument (closures are explained in module 7).
- `joined(separator:)` builds one string from an array of strings.
''', args=["swift", "is", "fun"]),
    C("Solution 5: greeting from two lines of input", r'''
if let name = readLine(), let city = readLine() {
    print("\(name) from \(city) says hello.")
} else {
    print("Missing input.")
}
''', r'''
Ada from London says hello.
''', r'''
- Two optional bindings separated by a comma must both succeed for the first block to run.
- With only one line of input, the second `readLine()` returns `nil` and the `else` branch runs.
''', stdin="Ada\nLondon\n"),
    C("Solution 6: ticket header with a matching rule", r'''
let args = Array(CommandLine.arguments.dropFirst())
let number = args.count > 0 ? args[0] : "0"
let customer = args.count > 1 ? args[1] : "unknown"

let first = "Ticket #\(number)"
let second = "Customer: \(customer)"
print(first)
print(second)
print(String(repeating: "-", count: max(first.count, second.count)))
''', r'''
Ticket #4521
Customer: Grace
---------------
''', r'''
- `condition ? a : b` (the ternary operator) supplies defaults when arguments are missing.
- `max(12, 15)` is 15, so the rule has 15 dashes.
- `String(repeating:count:)` builds a string of repeated text.
''', args=["4521", "Grace"]),
])

QZ = L("Quiz: Getting Started with Swift", 20, r'''
## Learning objectives

- Check your understanding of what Swift is, where it runs and how programs are compiled and run.
- Practise predicting the output of `print` calls.
''', quiz=[
    Q("mcq", "Which of these requires a Mac with Xcode?", 1, "SwiftUI apps and the iOS Simulator are part of Apple's tooling, which runs only on macOS. The language, the standard library and command-line programs work on Windows and Linux too.",
      options=["Compiling a command-line Swift program", "Running an iOS app in the Simulator", "Using arrays and dictionaries", "Writing async functions"]),
    Q("truefalse", "In a file named `main.swift`, statements may appear at the top level and run from top to bottom.", True,
      "`main.swift` is the program's entry point; its top-level code runs in order."),
    Q("output", "What does this program print?", "`1-2-3done` on a single line",
      "`separator: \"-\"` joins the values with hyphens and `terminator: \"\"` suppresses the newline, so the next `print` continues on the same line.",
      code='print(1, 2, 3, separator: "-", terminator: "")\nprint("done")'),
    Q("fill", "To insert the value of `score` into a string you write `\"Score: ____\"`.", "`\\(score)`",
      "String interpolation uses a backslash followed by the expression in parentheses."),
    Q("multi", "Which of these are tools of the Swift.org toolchain?", [0, 1, 3],
      "`swiftc` is the compiler, `swift` the driver (REPL, scripts, package commands) and `sourcekit-lsp` the language server. Xcode is an Apple IDE that *contains* a toolchain but is not part of the Swift.org toolchain.",
      options=["swiftc", "swift", "Xcode", "sourcekit-lsp"]),
    Q("debug", "Why does this line not compile?", "Swift string literals use double quotes. `'Hello'` is not valid; write `print(\"Hello\")`.",
      "Single quotes are not used for strings or characters in Swift.", code="print('Hello')"),
    Q("mcq", "What does `readLine()` return when there is no more input?", 2,
      "`readLine()` returns `String?`; at the end of input it returns `nil`.",
      options=["An empty string", "It crashes the program", "nil", "The text \"EOF\""]),
    Q("short", "What is the difference between `swiftc main.swift -o app` and `swift main.swift`?",
      "`swiftc` compiles the file into an executable named `app` that you run separately; `swift main.swift` compiles and runs it in one step without keeping an executable.",
      "Both use the same compiler; the difference is whether you keep a reusable executable."),
    Q("truefalse", "`CommandLine.arguments[0]` is the first argument the user typed after the program name.", False,
      "Element 0 is the path of the program itself; the user's arguments start at index 1."),
    Q("output", "What does this print?", "`Total: 12`",
      "The expression `a + b` inside the interpolation is evaluated to 12.", code='let a = 5\nlet b = 7\nprint("Total: \\(a + b)")'),
])

AS = L("Assignment: A Personal Profile Card", 60, r'''
## Learning objectives

- Combine constants, interpolation and `print` options in a complete program.
- Read input and arguments safely, with defaults.

Read the brief and requirements, write your program, then compare it with the reference solution.
''', assignment={
    "title": "Personal profile card",
    "brief": "Write a command-line program that prints a framed profile card. The person's name comes from the first line of standard input and the role from the first command-line argument. The card is framed by a border whose width fits the longest line.",
    "requirements": [
        "Read the name with `readLine()`; if there is no input, use `Anonymous`.",
        "Use the first command-line argument as the role; if there is none, use `Learner`.",
        "Print three content lines: `Name: <name>`, `Role: <role>`, `Language: Swift`.",
        "Frame them: the top and bottom border are `+`, then dashes, then `+`; each content line is printed as `| ` + line padded with spaces to the width of the longest line + ` |`.",
        "Use `let` for every value that does not change and string interpolation for the output.",
    ],
    "rubric": [("Program compiles without warnings and runs", 20), ("Input and argument handled, including defaults", 25),
               ("Border width computed from the longest line", 25), ("Lines padded correctly", 15), ("Readable code with constants and comments", 15)],
    "hints": ["`String(repeating: \"-\", count: n)` builds the border.", "`max` of the three line lengths gives the width.",
              "Pad a line with `String(repeating: \" \", count: width - line.count)`.", "`readLine() ?? \"Anonymous\"` gives a default when there is no input (module 4 explains `??`)."],
    "solution": C("Profile card", r'''
// Name from standard input, role from the first argument.
let name = readLine() ?? "Anonymous"
let args = CommandLine.arguments
let role = args.count > 1 ? args[1] : "Learner"

let lines = ["Name: \(name)", "Role: \(role)", "Language: Swift"]
let width = max(lines[0].count, lines[1].count, lines[2].count)
let border = "+" + String(repeating: "-", count: width + 2) + "+"

print(border)
for line in lines {
    let padding = String(repeating: " ", count: width - line.count)
    print("| \(line)\(padding) |")
}
print(border)
''', r'''
+--------------------+
| Name: Grace Hopper |
| Role: Developer    |
| Language: Swift    |
+--------------------+
''', r'''
- `readLine() ?? "Anonymous"` uses the *nil-coalescing* operator: if no line was read, the default is used.
- The longest line is `Name: Grace Hopper` with 18 characters, so `width` is 18 and the border has 18 + 2 = 20 dashes (one extra for the space on each side).
- `Role: Developer` and `Language: Swift` have 15 characters each, so they get 3 spaces of padding.
- The loop visits the three lines in order; `padding` is recomputed for each one.
''', stdin="Grace Hopper\n", args=["Developer"]),
})

MODULE = M("Getting Started with Swift", "What Swift is, where it runs, installing the toolchain on Windows, macOS and Linux, your first program, and how to run the course examples.", [
    S("Concepts", "Overview, installation and the first program.", [L1, L2, L3]),
    S("Practice", "Graded exercises on output, input and arguments.", [P]),
    S("Assessment", "Quiz and assignment.", [QZ, AS]),
])

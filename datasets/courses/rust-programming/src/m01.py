from h import ex, links

L1 = {
    "title": "Why Rust? Course Overview and Prerequisites",
    "minutes": 30,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- describe what Rust is, who maintains it and what kinds of software are written in it,
- explain the main design goals of Rust: performance, reliability and productivity,
- name the features that make Rust different from C, C++, Java, Python and Go,
- check that you have the prerequisites for this course and know how the course is organised.

## What Rust is

Rust is a general-purpose, compiled, statically typed programming language. It started as a personal project of
Graydon Hoare at Mozilla around 2006, became a Mozilla research project, and reached version 1.0 in May 2015. Since
2021 it has been looked after by the independent **Rust Foundation** and developed in the open by the Rust project
teams. A new stable compiler is released every six weeks, and code written for Rust 1.0 still compiles today:
the project takes backwards compatibility seriously.

Rust's promise is easy to state and hard to deliver: **the speed and control of C and C++ without their memory bugs.**
Rust programs compile to native machine code, have no garbage collector and no heavy runtime, and can run on
anything from a microcontroller to a cloud server. At the same time, the compiler refuses to build programs that
could read freed memory, write past the end of a buffer through a reference, or let two threads modify the same data
without synchronisation.

## Where Rust is used

| Area | Examples |
|---|---|
| Operating systems | drivers in the Linux kernel, components of Windows and Android |
| Command-line tools | `ripgrep`, `fd`, `bat`, the Cargo build tool itself |
| Web and network services | high-traffic back ends, proxies, content-delivery infrastructure |
| WebAssembly | code that runs in the browser at near-native speed |
| Embedded systems | firmware for microcontrollers without an operating system |
| Developer tooling | JavaScript and Python tool chains that were rewritten in Rust for speed |

## The three design goals

**Performance.** Rust has *zero-cost abstractions*: iterators, generics and closures compile to code that is as
fast as the hand-written loop you would otherwise write. There is no garbage collector pausing your program.

**Reliability.** The type system and the *ownership* model (Modules 5 and 6) catch memory errors and data races at
compile time. There is no `null`: a value that may be absent has the type `Option<T>`, and you must handle the
`None` case. Errors are values of type `Result<T, E>` that you cannot silently ignore.

**Productivity.** Rust ships with an excellent tool chain: `cargo` builds, tests, documents and publishes code;
`rustfmt` formats it; `clippy` lints it; `rust-analyzer` gives your editor completions and inline errors. The
compiler's error messages explain the problem and often suggest the fix.

## How Rust compares

| Question | C / C++ | Java / C# / Go | Python | Rust |
|---|---|---|---|---|
| Compiled to native code? | yes | partly (VM or runtime) | no (interpreted) | yes |
| Garbage collector? | no | yes | yes | no |
| Memory safety checked by compiler? | no | yes, at run time with GC | yes, at run time | yes, at compile time |
| Data races prevented? | no | no | GIL, partly | yes, at compile time |
| `null` references? | yes | yes | `None` everywhere | no: `Option<T>` |

The price you pay is a steeper start. The rules about ownership and borrowing feel strict for the first few weeks.
This course introduces them slowly, shows the error messages you will meet, and explains how to fix each one.

## A first look

This complete program adds up a list of numbers and prints the result. Do not worry about every detail yet; each
part is covered in the coming modules.

```rust
fn main() {
    let prices = [12.50, 3.25, 8.00];
    let total: f64 = prices.iter().sum();
    println!("Total: {total:.2}");
}
```

- `fn main()` is where every Rust program starts.
- `let` creates a variable. `[12.50, 3.25, 8.00]` is an array of three floating-point numbers.
- `prices.iter().sum()` walks over the array and adds the values. The `: f64` tells the compiler which number type
  the sum should have.
- `println!` prints a line. `{total:.2}` inserts the variable `total` with two decimal places.

## Prerequisites

You will get the most out of this course if you can already:

- write a small program in any language using variables, `if`, loops and functions,
- open a terminal (Command Prompt or PowerShell on Windows, Terminal on macOS or Linux) and run a command,
- create and edit text files in a code editor.

You do **not** need to know C, C++ or anything about memory management. Module 5 explains the stack and the heap from scratch.

## How this course is organised

Each of the 18 modules has three sections:

1. **Concepts**: lessons with explanations, tables, complete runnable examples with their exact output and a
   line-by-line explanation, and a list of common mistakes.
2. **Practice**: exercises graded beginner, intermediate and advanced, a debugging exercise and a real-world
   scenario, with hints and solutions.
3. **Assessment**: a quiz with an answer key and a programming assignment with an evaluation rubric and a reference solution.

The course ends with a capstone project (a command-line inventory manager) and a final assessment.

## Common mistakes

- **Expecting Rust to feel like Python or JavaScript on day one.** Rust asks you to think about who owns each value.
  That is a new skill; give it time and read the compiler's messages carefully: they are written to teach.
- **Fighting the compiler with copies everywhere.** Adding `.clone()` until the code compiles works, but hides the
  design problem. Modules 5 and 6 teach the right fix.
- **Confusing Rust editions with versions.** The *edition* (2015, 2018, 2021, 2024) selects language rules and is
  set per project; the *compiler version* (for example 1.90 or later) changes every six weeks. This course uses edition 2021.

## Key points

- Rust is a compiled, statically typed language with no garbage collector.
- Its compiler prevents memory errors and data races before the program ever runs.
- The tool chain (rustup, cargo, rustfmt, clippy, rust-analyzer) is part of what makes Rust productive.
""",
    "code": [
        ex("Adding up prices", r"""
fn main() {
    let prices = [12.50, 3.25, 8.00];
    let total: f64 = prices.iter().sum();
    println!("Items: {}", prices.len());
    println!("Total: {total:.2}");
    println!("Average: {:.2}", total / prices.len() as f64);
}
""", """
Items: 3
Total: 23.75
Average: 7.92
""", r"""
- `prices.len()` returns the number of elements (3) as a `usize`, Rust's unsigned type for sizes and indexes.
- `{total:.2}` prints `23.75` with exactly two decimals.
- `prices.len() as f64` converts the length to a floating-point number, because Rust never mixes number types
  automatically: dividing an `f64` by a `usize` would not compile. 23.75 / 3 = 7.9166..., printed as `7.92`.
"""),
    ],
    "links": links("learn", "book", "v_fcc_complete"),
}

L2 = {
    "title": "Installing Rust: rustup, Cargo and VS Code",
    "minutes": 40,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- install the Rust tool chain with rustup on Windows, macOS or Linux,
- explain what rustup, rustc and cargo each do,
- keep the tool chain up to date and add components such as `rustfmt` and `clippy`,
- set up Visual Studio Code with the rust-analyzer extension.

## The pieces of the tool chain

| Tool | What it does |
|---|---|
| `rustup` | installs and updates Rust tool chains (stable, beta, nightly) and their components |
| `rustc` | the compiler: turns a `.rs` file into an executable |
| `cargo` | the build tool and package manager: creates projects, downloads dependencies, builds, runs and tests |
| `rustfmt` | formats source code in the standard style (`cargo fmt`) |
| `clippy` | a linter with hundreds of checks for common mistakes (`cargo clippy`) |
| `rust-analyzer` | the language server your editor uses for completion, inline errors and refactoring |

Always install Rust through **rustup**, the official installer linked from <https://www.rust-lang.org/tools/install>.
Packages from Linux distributions or other package managers are often several versions old.

## Windows

1. Rust on Windows uses Microsoft's linker. If you do not have it, the installer offers to install the
   **Visual Studio C++ Build Tools** (the "Desktop development with C++" workload). Accept: without them `rustc`
   cannot produce executables and you will see an error about `link.exe`.
2. Download and run `rustup-init.exe` from the official install page. Choose the default installation (option 1).
3. Close and reopen your terminal so that the new `PATH` (which includes `%USERPROFILE%\.cargo\bin`) is loaded.

## macOS

1. Install Apple's command-line tools (they provide the linker): `xcode-select --install`.
2. In Terminal run the command shown on the install page:

```text
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

3. Choose the default installation, then either open a new terminal or run `source "$HOME/.cargo/env"`.

## Linux

1. Make sure a C linker is installed (`build-essential` on Debian/Ubuntu, `gcc` on Fedora).
2. Run the same `curl ... | sh` command as on macOS and choose the default installation.
3. Open a new terminal or run `source "$HOME/.cargo/env"`.

## Checking the installation

```text
rustc --version
cargo --version
rustup --version
```

Each command prints a version number, for example `rustc 1.NN.0 (...)`. If you see "command not found", the
terminal has not picked up the new `PATH`: open a new terminal window.

## Keeping Rust up to date

| Command | Effect |
|---|---|
| `rustup update` | installs the newest stable compiler (released every six weeks) |
| `rustup component add rustfmt clippy` | adds the formatter and linter (usually installed by default) |
| `rustup doc` | opens the complete offline documentation, including the Rust book, in your browser |
| `rustup self uninstall` | removes everything rustup installed |
| `rustup toolchain list` | shows the installed tool chains |

## Visual Studio Code and rust-analyzer

1. Install Visual Studio Code from its official website.
2. Open the Extensions view (Ctrl+Shift+X, or Cmd+Shift+X on macOS) and install **rust-analyzer** (publisher:
   *The Rust Programming Language*). Do not install the old, deprecated "Rust" extension at the same time.
3. Open a folder that contains a Cargo project (a `Cargo.toml` file). rust-analyzer indexes it and then shows types
   next to variables, red underlines for errors, and "Run | Debug" links above `fn main`.
4. Optional: enable "Format on Save" in settings so rustfmt formats your file whenever you save.

For step-through debugging install the **CodeLLDB** extension (macOS/Linux) or use the Microsoft **C/C++**
extension on Windows; both are optional for this course.

## A program to test your set-up

The example below uses only the standard library. It prints facts that the compiler knows about the machine it
compiled for, which confirms that compiling and running both work.

## Common mistakes

- **Missing linker.** Errors such as `linker 'cc' not found` (macOS/Linux) or `link.exe not found` (Windows) mean
  step 1 of your platform was skipped. Install the build tools and try again; Rust itself does not need reinstalling.
- **Old terminal window.** The installer changes `PATH`, but already-open terminals keep the old value.
- **Two Rust installations.** A distribution package and rustup can fight over which `rustc` runs. Remove the
  distribution package and keep rustup.
- **Running VS Code on a single file.** rust-analyzer works best when you open the *folder* that contains
  `Cargo.toml`. On a lone `.rs` file it shows only limited help.
""",
    "code": [
        ex("Checking that the tool chain works", r"""
fn main() {
    let pointer_bits = std::mem::size_of::<usize>() * 8;
    println!("Rust is installed and working.");
    println!("usize is {} bits wide on this target.", pointer_bits);
    println!("An i32 takes {} bytes.", std::mem::size_of::<i32>());
    println!("A char takes {} bytes.", std::mem::size_of::<char>());
}
""", """
Rust is installed and working.
usize is 64 bits wide on this target.
An i32 takes 4 bytes.
A char takes 4 bytes.
""", r"""
- `std::mem::size_of::<usize>()` returns the size of the type `usize` in bytes. The `::<usize>` part (called the
  *turbofish*) tells a generic function which type to use.
- On a 64-bit computer `usize` is 8 bytes, so the program prints 64. On a 32-bit target it would print 32.
- An `i32` is always 4 bytes. A `char` is also 4 bytes because Rust's `char` holds any Unicode scalar value, not just ASCII.
"""),
    ],
    "links": links("install", "rustup", "b_install", "vscode", "ra"),
}

L3 = {
    "title": "Hello, World! Anatomy of a Rust Program",
    "minutes": 45,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- write, compile and run a Rust program with `rustc` and with `cargo`,
- explain each part of `fn main`, statements, semicolons and macros,
- format output with `println!`, `print!` and `eprintln!`, placeholders, width, alignment and precision,
- write comments and documentation comments,
- run the downloadable examples of this course.

## The smallest program

Create a folder, and in it a file named `main.rs`:

```rust
fn main() {
    println!("Hello, world!");
}
```

Compile and run it:

```text
rustc main.rs
./main            (Windows: .\main.exe)
```

`rustc` produced an executable file; running it prints `Hello, world!`. The executable does not need Rust to be
installed: you can copy it to another computer with the same operating system and run it there.

## The parts

- `fn` declares a function. `main` is special: it is the entry point where every executable starts.
- The body is enclosed in `{ }`. Rust's style uses four spaces of indentation and the opening brace on the same line.
- `println!` ends with `!`, which means it is a **macro**, not a function. Macros generate code at compile time; that is
  how `println!` can take a variable number of arguments and check the format string while compiling.
- `"Hello, world!"` is a string literal.
- The statement ends with a semicolon.

## Formatting output

| Placeholder | Meaning | Example | Output |
|---|---|---|---|
| `{}` | display the value | `println!("{}", 42)` | `42` |
| `{name}` | a variable captured by name | `println!("{x}")` | value of `x` |
| `{0} {1} {0}` | positional arguments | `println!("{0}-{1}-{0}", "a", "b")` | `a-b-a` |
| `{:?}` | debug representation | `println!("{:?}", "hi")` | `"hi"` |
| `{:>8}` / `{:<8}` / `{:^8}` | right / left / centre in 8 characters | `println!("[{:>5}]", 7)` | `[    7]` |
| `{:.2}` | two digits after the decimal point | `println!("{:.2}", 3.14159)` | `3.14` |
| `{:05}` | pad with zeros to width 5 | `println!("{:05}", 42)` | `00042` |
| `{:x}` / `{:b}` | hexadecimal / binary | `println!("{:x}", 255)` | `ff` |
| `{{` and `}}` | literal braces | `println!("{{}}")` | `{}` |

Related macros:

- `print!` prints without a newline.
- `eprintln!` prints to standard error, which is where error messages belong (it stays visible when standard output
  is redirected to a file).
- `format!` builds a `String` instead of printing.

## Comments

```rust
// A line comment: ignored by the compiler.

/* A block comment
   can span several lines. */

/// A documentation comment: describes the item below it.
/// `cargo doc` turns these into HTML documentation.
fn area(width: u32, height: u32) -> u32 {
    width * height
}
```

## Compiling with Cargo instead

Real projects use Cargo (Module 2 covers it fully):

```text
cargo new hello
cd hello
cargo run
```

`cargo new` creates `Cargo.toml` and `src/main.rs` containing the hello-world program; `cargo run` compiles and runs it.

## Running the course examples

Every runnable example in this course is a complete single-file program. The last lesson of each module has a
downloadable text file with all of that module's examples. To run one:

1. Save the example as `main.rs` (or paste it into `src/main.rs` of a Cargo project).
2. Run `rustc --edition 2021 main.rs` and then the executable, or `cargo run` in the project.
3. Compare what you see with the "Expected output" block.

The `--edition 2021` flag matters when you call `rustc` directly: without it `rustc` uses the 2015 edition rules,
and some examples would not compile. Cargo projects set the edition in `Cargo.toml`.

Some examples are marked as demonstrating a **compiler error**. For those, the expected output is the key line of
the error, for example `error[E0382]: borrow of moved value`, and the lesson explains how to fix it.

## Common mistakes

- **Forgetting the `!`.** `println("hi")` fails with "expected function, found macro".
- **Mismatched placeholders.** `println!("{} {}", a)` does not compile: there are two placeholders and one argument.
  The check happens at compile time.
- **Single quotes for strings.** `'hello'` is not a string in Rust: single quotes are for a single `char`, such as `'h'`.
- **Missing `--edition 2021`.** Edition 2015 lacks some features used in this course; Cargo projects are not affected.
""",
    "code": [
        ex("Formatting a small report", r"""
fn main() {
    let name = "Widget";
    let quantity = 7;
    let price = 3.5;

    println!("Hello, Rust!");
    println!("{} x {} at {:.2} each", quantity, name, price);
    println!("[{:<10}] [{:>6}] [{:^7}]", name, quantity, "ok");
    println!("Code: {:05}  hex: {:x}  binary: {:b}", 42, 255, 5);
    println!("Total: {:.2}", quantity as f64 * price);
    println!("Debug view of the name: {:?}", name);
    println!("Braces are written as {{}}");
}
""", """
Hello, Rust!
7 x Widget at 3.50 each
[Widget    ] [     7] [  ok   ]
Code: 00042  hex: ff  binary: 101
Total: 24.50
Debug view of the name: "Widget"
Braces are written as {}
""", r"""
- Line 2: `{:.2}` prints `3.5` as `3.50`.
- Line 3: `{:<10}` pads `Widget` (6 characters) with 4 spaces on the right; `{:>6}` puts 5 spaces before `7`;
  `{:^7}` centres `ok` in 7 characters: 5 spaces are split 2 left and 3 right (the extra space goes right).
- Line 4: `{:05}` pads 42 with zeros to five digits; `{:x}` is hexadecimal (`ff`); `{:b}` is binary (`101`).
- `quantity as f64 * price` converts the integer before multiplying: 7.0 x 3.5 = 24.5.
- `{:?}` prints the string with quotes, which is useful when debugging (you see empty strings and spaces clearly).
- `{{}}` prints literal braces.
"""),
        ex("Captured identifiers, print! and format!", r"""
fn main() {
    let language = "Rust";
    let year = 2015;
    let summary = format!("{language} 1.0 was released in {year}.");
    println!("{summary}");

    print!("Counting: ");
    for i in 1..=3 {
        print!("{i} ");
    }
    println!();

    let width = 12;
    println!("[{language:>width$}]");
    println!("[{:>1$}]", "right", width);
}
""", """
Rust 1.0 was released in 2015.
Counting: 1 2 3
[        Rust]
[       right]
""", r"""
- `format!` works like `println!` but returns the text as a `String`, stored in `summary`.
- `{language}` captures the variable directly from the surrounding scope (available since Rust 1.58).
- `print!` does not add a newline; `println!()` with no arguments ends the line. Note the trailing space after `3`.
- `{language:>width$}` takes the width from the variable `width`; `{:>1$}` takes it from positional argument 1.
  Both right-align in 12 characters.
"""),
    ],
    "links": links("b_hello", "s_fmt", "rustc"),
}

L4 = {
    "title": "Practice: First Programs and Formatted Output",
    "minutes": 45,
    "body": r"""
## Learning objectives

- Practise writing, compiling and running complete Rust programs.
- Use placeholders, alignment, precision and padding in `println!`.
- Read a compiler error, find the cause and fix it.

## How to use this lesson

Try every exercise yourself before looking at the solution. Type the code rather than copying it: the compiler's
messages for your typos are part of the learning.

## Exercise 1 (beginner): introduce yourself

Write a program that prints three lines: your name, the language you are learning, and the current module number,
using one `println!` per line and at least one captured identifier (`{name}`).

*Hint:* store each value in a `let` variable first.

## Exercise 2 (beginner): a table of squares

Print the numbers 1 to 5 with their squares and cubes in right-aligned columns of width 4. The solution below uses
a `for` loop, which Module 4 explains in detail: `for n in 1..=5` repeats the body for n = 1, 2, 3, 4, 5.

## Exercise 3 (intermediate): a receipt

Given three item names, quantities and unit prices, print a receipt where names are left-aligned in 10 characters,
quantities right-aligned in 3, and line totals right-aligned in 8 with two decimals, followed by a grand total.

## Exercise 4 (advanced): number bases

For the numbers 10, 64 and 255 print decimal, binary padded to 8 digits, octal and upper-case hexadecimal with a
`0x` prefix. Look up `{:08b}`, `{:o}` and `{:#X}` in the `std::fmt` documentation.

## Debugging exercise

This program does not compile. Find the two mistakes before reading on.

```rust
fn main() {
    let city = "Lisbon";
    println("Welcome to {}", city);
    println!("{} has {} hills", city);
}
```

**What is wrong:**

1. `println` is missing its `!`. The compiler says `expected function, found macro println` and suggests `println!`.
2. The second format string has two `{}` placeholders but only one argument. The error is
   `2 positional arguments in format string, but there is 1 argument`. Add the missing value, for example `7`.

## Real-world scenario: a build status line

Continuous-integration tools print compact status lines. Write a program that prints a line such as
`[PASS] unit-tests      42/42 100.0%` where the label is left-aligned in 14 characters and the percentage has one
decimal. The solution for Exercise 3 shows the techniques; try this one on your own.
""",
    "code": [
        ex("Solution: a table of squares", r"""
fn main() {
    println!("{:>4}{:>4}{:>4}", "n", "n^2", "n^3");
    for n in 1..=5 {
        println!("{:>4}{:>4}{:>4}", n, n * n, n * n * n);
    }
}
""", """
   n n^2 n^3
   1   1   1
   2   4   8
   3   9  27
   4  16  64
   5  25 125
""", r"""
- Each column is `{:>4}`: right-aligned in four characters, so numbers line up on their last digit.
- The header uses the same widths so the titles sit above their columns.
"""),
        ex("Solution: a receipt", r"""
fn main() {
    let (a, qa, pa) = ("Pencil", 3, 0.45);
    let (b, qb, pb) = ("Notebook", 2, 2.99);
    let (c, qc, pc) = ("Eraser", 1, 0.8);

    let ta = qa as f64 * pa;
    let tb = qb as f64 * pb;
    let tc = qc as f64 * pc;

    println!("{:<10}{:>3}{:>8.2}", a, qa, ta);
    println!("{:<10}{:>3}{:>8.2}", b, qb, tb);
    println!("{:<10}{:>3}{:>8.2}", c, qc, tc);
    println!("{}", "-".repeat(21));
    println!("{:<13}{:>8.2}", "TOTAL", ta + tb + tc);
}
""", """
Pencil      3    1.35
Notebook    2    5.98
Eraser      1    0.80
---------------------
TOTAL            8.13
""", r"""
- `let (a, qa, pa) = (...)` creates three variables at once from a *tuple* (Module 3).
- `{:>8.2}` combines width 8, right alignment and two decimals.
- `"-".repeat(21)` builds a string of 21 dashes, the width of one receipt line (10 + 3 + 8).
- 1.35 + 5.98 + 0.80 = 8.13.
"""),
        ex("Solution: number bases", r"""
fn main() {
    for n in [10, 64, 255] {
        println!("{:>3} = {:08b} = {:o} (octal) = {:#X}", n, n, n, n);
    }
}
""", """
 10 = 00001010 = 12 (octal) = 0xA
 64 = 01000000 = 100 (octal) = 0x40
255 = 11111111 = 377 (octal) = 0xFF
""", r"""
- `{:08b}` prints binary padded with zeros to eight digits.
- `{:o}` is octal: 10 = 1x8 + 2 = `12`, 64 = `100`, 255 = 3x64 + 7x8 + 7 = `377`.
- `{:#X}` is upper-case hexadecimal; the `#` adds the `0x` prefix.
"""),
    ],
}

L5 = {
    "title": "Quiz: Getting Started with Rust",
    "minutes": 20,
    "body": r"""
## Learning objectives

- Check your understanding of the Rust tool chain, the structure of a program and formatted output.

Answer every question before opening the answer key at the end.
""",
    "quiz": [
        {"type": "mcq", "q": "Which tool installs and updates the Rust compiler and its components?",
         "options": ["cargo", "rustup", "rustc", "rust-analyzer"], "answer": 1,
         "explain": "rustup manages tool chains. rustc is the compiler, cargo the build tool, rust-analyzer the editor language server."},
        {"type": "truefalse", "q": "Rust uses a garbage collector to free memory that is no longer used.", "answer": False,
         "explain": "Rust has no garbage collector. Memory is freed deterministically when its owner goes out of scope (Module 5)."},
        {"type": "output", "q": "What does this program print?",
         "code": 'fn main() {\n    println!("[{:>5}]", 42);\n}', "answer": "[   42]",
         "explain": "`{:>5}` right-aligns the value in five characters: three spaces and then 42."},
        {"type": "fill", "q": "`println` ends with `!` because it is a ____, not a function.", "answer": "macro",
         "explain": "Macros are expanded at compile time; that lets println! accept any number of arguments and check them."},
        {"type": "multi", "q": "Which of these commands are part of a normal Rust installation made with rustup? (choose all that apply)",
         "options": ["rustc --version", "cargo new demo", "npm install rust", "rustup update"], "answer": [0, 1, 3],
         "explain": "rustc, cargo and rustup are installed by rustup. npm is the Node.js package manager and has nothing to do with Rust."},
        {"type": "debug", "q": "Why does this program fail to compile?",
         "code": 'fn main() {\n    let total = 10;\n    println!("Total: {} {}", total);\n}',
         "answer": "The format string has two placeholders but only one argument is supplied.",
         "explain": "println! checks placeholders against arguments at compile time. Remove one `{}` or add a second argument."},
        {"type": "mcq", "q": "What is the purpose of `--edition 2021` in `rustc --edition 2021 main.rs`?",
         "options": ["It selects the compiler version to download", "It selects the language edition rules used to compile the file",
                     "It turns on optimisations", "It produces a 2021-compatible Windows executable"], "answer": 1,
         "explain": "Editions select language rules. rustc defaults to the 2015 edition; Cargo projects set the edition in Cargo.toml."},
        {"type": "output", "q": "What does this print?", "code": 'fn main() {\n    println!("{:.1}|{:03}|{{x}}", 2.26, 7);\n}',
         "answer": "2.3|007|{x}",
         "explain": "`{:.1}` rounds 2.26 to one decimal: 2.3; `{:03}` pads 7 to 007; `{{x}}` prints the literal text {x}."},
        {"type": "short", "q": "Name the editor extension recommended for Rust in VS Code and two things it provides.",
         "answer": "rust-analyzer: for example code completion, inline type hints, error underlines, go to definition, Run/Debug links.",
         "explain": "rust-analyzer is the official language server; it works best when you open the folder containing Cargo.toml."},
        {"type": "truefalse", "q": "On Windows, Rust needs the Microsoft C++ build tools (or another linker) to produce executables.",
         "answer": True, "explain": "The default Windows target uses the MSVC linker; rustup-init offers to install the build tools."},
    ],
}

L6 = {
    "title": "Assignment: A Formatted Course Banner",
    "minutes": 60,
    "body": r"""
## Learning objectives

- Write a complete program that combines variables, arithmetic and formatted output.
- Produce output that matches a specification character for character.
""",
    "assignment": {
        "title": "Course banner and timetable",
        "brief": "Write a program that prints a boxed banner for this course followed by a small timetable of the first "
                 "four modules with their planned hours and the total. The output must match the reference exactly.",
        "requirements": [
            "Store the course code, title and the four module names and hours in variables (no hard-coded totals).",
            "Print a box 40 characters wide made of `+`, `-` and `|`, with the course code and title centred inside.",
            "Print one line per module: module number right-aligned in 2, name left-aligned in 28, hours right-aligned in 6 with one decimal.",
            "Print the total hours computed by the program, aligned with the hours column.",
            "The program must compile without warnings.",
        ],
        "rubric": [("Program compiles and runs without warnings", 20), ("Banner box correct and centred", 25),
                   ("Timetable columns aligned as specified", 25), ("Total computed, not hard-coded", 15),
                   ("Readable code: meaningful names, consistent formatting", 15)],
        "hints": ["`\"-\".repeat(38)` builds the horizontal edge.", "`{:^38}` centres text inside the box.",
                  "Keep the hours as `f64` so you can print `{:>6.1}`."],
        "solution": ex("Course banner", r"""
fn main() {
    let code = "RUST-101";
    let title = "Rust Programming";
    let (m1, h1) = ("Getting Started", 3.0);
    let (m2, h2) = ("Cargo and the Toolchain", 3.5);
    let (m3, h3) = ("Variables and Data Types", 4.0);
    let (m4, h4) = ("Functions and Control Flow", 4.5);

    let edge = format!("+{}+", "-".repeat(38));
    println!("{edge}");
    println!("|{:^38}|", code);
    println!("|{:^38}|", title);
    println!("{edge}");

    println!("{:>2} {:<28}{:>6.1}", 1, m1, h1);
    println!("{:>2} {:<28}{:>6.1}", 2, m2, h2);
    println!("{:>2} {:<28}{:>6.1}", 3, m3, h3);
    println!("{:>2} {:<28}{:>6.1}", 4, m4, h4);
    println!("{:>31}{:>6.1}", "Total", h1 + h2 + h3 + h4);
}
""", """
+--------------------------------------+
|               RUST-101               |
|           Rust Programming           |
+--------------------------------------+
 1 Getting Started                3.0
 2 Cargo and the Toolchain        3.5
 3 Variables and Data Types       4.0
 4 Functions and Control Flow     4.5
                          Total  15.0
""", r"""
- The edge is `+` followed by 38 dashes and `+`: 40 characters in total.
- `{:^38}` centres each text inside the 38 characters between the `|` borders.
- Each module line is 2 + 1 + 28 + 6 = 37 characters wide. The total line right-aligns `Total` in 31 characters
  (the width of the number and name columns) so the hours column of the total lines up with the module hours.
"""),
    },
}

MODULE = {
    "title": "Getting Started with Rust",
    "description": "What Rust is and why it exists, installing the tool chain on every platform, VS Code with "
                   "rust-analyzer, the anatomy of a program and formatted output.",
    "sections": [
        {"title": "Concepts", "description": "Rust overview, installation and your first programs.", "lessons": [L1, L2, L3]},
        {"title": "Practice", "description": "Exercises on first programs and formatted output.", "lessons": [L4]},
        {"title": "Assessment", "description": "Quiz and assignment for Module 1.", "lessons": [L5, L6]},
    ],
}

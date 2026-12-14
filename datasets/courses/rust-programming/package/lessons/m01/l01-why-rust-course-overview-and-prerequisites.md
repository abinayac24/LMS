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

#### Example: Adding up prices

```rust
fn main() {
    let prices = [12.50, 3.25, 8.00];
    let total: f64 = prices.iter().sum();
    println!("Items: {}", prices.len());
    println!("Total: {total:.2}");
    println!("Average: {:.2}", total / prices.len() as f64);
}
```

Expected output:

```text
Items: 3
Total: 23.75
Average: 7.92
```

- `prices.len()` returns the number of elements (3) as a `usize`, Rust's unsigned type for sizes and indexes.
- `{total:.2}` prints `23.75` with exactly two decimals.
- `prices.len() as f64` converts the length to a floating-point number, because Rust never mixes number types
  automatically: dividing an `f64` by a `usize` would not compile. 23.75 / 3 = 7.9166..., printed as `7.92`.

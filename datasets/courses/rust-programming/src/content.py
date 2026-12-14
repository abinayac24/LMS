"""RUST-101 Rust Programming: course data for datasets/tools/course_gen.py (see datasets/tools/COURSE_SPEC.md)."""

import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

MODULE_FILES = [f"m{i:02d}" for i in range(1, 19)]
MODULES = [importlib.import_module(name).MODULE for name in MODULE_FILES
           if os.path.exists(os.path.join(HERE, name + ".py"))]

COURSE = {
    "code": "RUST-101",
    "title": "Rust Programming",
    "subject": "Rust",
    "fence": "rust",
    "ext": "rs",
    "tags": ["programming", "rust", "systems-programming", "ownership", "memory-safety", "concurrency", "cargo"],
    "summary": (
        "A complete, hands-on Rust course from the first program to a tested command-line application. You learn the "
        "toolchain (rustup, Cargo, rust-analyzer), the core language (variables, types, functions, control flow), the "
        "ideas that make Rust different (ownership, borrowing, references, slices and lifetimes), data modelling with "
        "structs, enums and pattern matching, collections, error handling with Result, Option and the ? operator, "
        "generics and traits, closures and iterators, smart pointers (Box, Rc, RefCell), safe concurrency with threads, "
        "channels, Arc and Mutex, modules and testing. Every runnable example is a complete program whose output is "
        "shown and was checked by compiling and running it. The course ends with a capstone inventory tool and a final assessment."
    ),
    "description": r"""
## About this course

Rust is a compiled, statically typed systems programming language that gives you the speed and low-level control of
C and C++ while preventing whole classes of bugs (use-after-free, data races, null pointer dereferences) at compile
time. It is used for command-line tools, web services, operating-system components, embedded firmware, game engines,
browsers and blockchain systems. This course takes you from zero to writing, structuring and testing real Rust programs.

## Who it is for

- Programmers who already know the basics of one language (Python, JavaScript, Java, C#, C, Go ...) and want to learn Rust properly.
- Students who want to understand how memory and ownership work without learning them the hard way in C.

You should be comfortable with variables, `if` statements, loops and functions in some language, and with running a
command in a terminal. No previous Rust or systems-programming experience is needed.

## Installation (summary)

Module 1 walks through each step for Windows, macOS and Linux. In short:

1. Install Rust with **rustup**, the official installer from <https://www.rust-lang.org/tools/install>.
   On Windows run `rustup-init.exe` (it may ask you to install the Visual Studio C++ Build Tools first);
   on macOS and Linux run the one-line `curl ... | sh` command shown on that page.
2. Check the installation: `rustc --version` and `cargo --version`.
3. Install Visual Studio Code and its **rust-analyzer** extension for completion, inline errors and formatting.

## How the course is organised

| Part | Modules | Topics |
|---|---|---|
| Beginner | 1-4 | toolchain and Cargo, variables and types, functions and control flow |
| Core Rust | 5-8 | ownership, borrowing and slices, structs, enums and pattern matching |
| Intermediate | 9-13 | collections, error handling, generics and traits, lifetimes, closures and iterators |
| Advanced | 14-16 | smart pointers, concurrency, modules, crates and testing |
| Practice and readiness | 17-18 | real-world projects, capstone project and final assessment |

Every module has three sections: **Concepts** (explanations with complete, runnable examples), **Practice**
(graded exercises, a debugging exercise and a real-world scenario, with solutions) and **Assessment** (a quiz with an
answer key and a programming assignment with a rubric and a reference solution).

## Running the examples

Each module's last lesson has a downloadable text file with every example of the module. Each example is a single
file. Save it as `main.rs` and run:

```text
rustc --edition 2021 main.rs
./main          (Windows: .\main.exe)
```

or create a Cargo project with `cargo new demo`, paste the example into `demo/src/main.rs` and run `cargo run`.
The examples use only the standard library. A few Cargo examples need crates from crates.io; they say so and are
marked as not runnable on their own. Examples that demonstrate a compiler error are labelled: the expected output
is the key line of the error message.
""",
    "objectives": [
        "Install and use the Rust toolchain: rustup, rustc, Cargo, rustfmt, Clippy and rust-analyzer in VS Code.",
        "Write Rust programs with variables, scalar and compound types, functions, expressions and control flow.",
        "Explain ownership, moves, copying, borrowing and slices, and read and fix borrow-checker errors.",
        "Model data with structs, enums and methods, and process it with exhaustive pattern matching.",
        "Use Vec, String, HashMap and other standard collections, closures and iterator chains.",
        "Handle errors idiomatically with Result, Option, the ? operator and custom error types.",
        "Write reusable code with generics, traits, trait bounds, trait objects and explicit lifetimes.",
        "Use Box, Rc and RefCell, and write safe concurrent programs with threads, channels, Arc and Mutex.",
        "Organise code into modules and crates, and write unit tests with #[test] and cargo test.",
        "Design, build and test a complete command-line application in Rust.",
    ],
    "duration": "70 hours",
    "modules": MODULES,
}

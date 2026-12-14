## Learning objectives

By the end of this lesson you will be able to:

- create binary and library projects with `cargo new`,
- explain the purpose of `Cargo.toml`, `Cargo.lock`, `src/` and `target/`,
- build, run and check a project, in debug and release mode,
- pass command-line arguments to a program run through Cargo.

## Why Cargo

`rustc` compiles one crate at a time and knows nothing about downloading libraries, running tests or building in
different modes. **Cargo** does all of that. Almost every Rust project, from a 20-line tool to the Rust compiler
itself, is a Cargo project, and the commands are the same everywhere.

## Creating a project

```text
cargo new inventory          # a binary (executable) project
cargo new --lib textstats    # a library project
```

`cargo new inventory` creates:

```text
inventory/
├── Cargo.toml
├── .gitignore
└── src/
    └── main.rs
```

It also initialises a Git repository (pass `--vcs none` to skip that). A library project has `src/lib.rs` instead
of `src/main.rs`.

## Cargo.toml

```toml
[package]
name = "inventory"
version = "0.1.0"
edition = "2021"

[dependencies]
```

| Key | Meaning |
|---|---|
| `name` | the package name; also the name of the executable |
| `version` | the package version, following semantic versioning (`MAJOR.MINOR.PATCH`) |
| `edition` | the language edition the compiler uses for this package |
| `[dependencies]` | the libraries (crates) this package uses (next lesson) |

The format is **TOML**: `key = value` pairs grouped under `[section]` headers.

## Building and running

| Command | What it does |
|---|---|
| `cargo build` | compiles a debug build into `target/debug/inventory` |
| `cargo run` | builds if needed, then runs the program |
| `cargo run -- arg1 arg2` | everything after `--` is passed to your program, not to Cargo |
| `cargo check` | type-checks without producing an executable; much faster, ideal while writing code |
| `cargo build --release` | optimised build into `target/release/` |
| `cargo clean` | deletes `target/` |

Debug builds compile quickly, contain debugging information and check integer overflow at run time. Release
builds take longer to compile but can run many times faster. Always measure performance with `--release`.

Cargo rebuilds only what changed. The first `cargo run` prints `Compiling inventory v0.1.0`, a second run without
changes goes straight to `Running target/debug/inventory`.

## Cargo.lock

The first build creates `Cargo.lock`, which records the exact version of every dependency that was used. Commit it
for applications so that every build uses identical versions. `cargo update` deliberately moves to newer compatible versions.

## Crates and packages

- A **crate** is one compilation unit: either a binary crate (has `main`) or a library crate (has `lib.rs`).
- A **package** is what `Cargo.toml` describes: one or more crates. A package may contain one library crate and any
  number of binary crates (extra binaries go in `src/bin/`).

Module 16 returns to crates and modules in depth.

## Debug or release at run time

The `cfg!` macro tells a program how it was compiled. `cfg!(debug_assertions)` is `true` in debug builds and
`false` in release builds. The first example uses it. Compiled with `rustc main.rs` or `cargo run`, it is a debug
build; with `rustc -O main.rs` or `cargo run --release`, it is a release build.

## Common mistakes

- **Running `cargo run` outside the project.** Cargo looks for `Cargo.toml` in the current folder or a parent;
  otherwise it reports `could not find Cargo.toml`.
- **Forgetting `--` before program arguments.** `cargo run --verbose` makes *Cargo* verbose; `cargo run -- --verbose`
  passes `--verbose` to your program.
- **Benchmarking debug builds.** Debug builds are deliberately slow. Use `--release`.
- **Committing `target/`.** It can be gigabytes. The generated `.gitignore` already excludes it.

#### Example: Which build profile am I?

```rust
fn main() {
    if cfg!(debug_assertions) {
        println!("This is a debug build: overflow checks are on.");
    } else {
        println!("This is a release build: optimised for speed.");
    }
    let os = std::env::consts::OS;
    let family = std::env::consts::FAMILY;
    println!("Compiled for the {family} family ({} characters in the OS name).", os.len());
}
```

Expected output:

```text
This is a debug build: overflow checks are on.
Compiled for the unix family (5 characters in the OS name).
```

- `cfg!(debug_assertions)` is evaluated at compile time. The examples in this course are compiled without `-O`,
  so the first branch runs.
- `std::env::consts::OS` and `FAMILY` are constants set for the target. In the Linux container used to check these
  examples they are `"linux"` (5 characters) and `"unix"`. On Windows you would see `windows` for both, on macOS
  `macos` and `unix`.

#### Example: Reading command-line arguments

```rust
use std::env;

fn main() {
    let args: Vec<String> = env::args().collect();
    println!("Received {} extra argument(s).", args.len() - 1);
    for (i, arg) in args.iter().enumerate().skip(1) {
        println!("  {i}: {arg}");
    }
}
```

Expected output:

```text
Received 2 extra argument(s).
  1: report
  2: --verbose
```

- `env::args()` yields the program name followed by every argument. `collect()` gathers them into a `Vec<String>`.
- The program name (index 0) is skipped with `.skip(1)`, and `args.len() - 1` does not count it.
- This run used the arguments `report --verbose`. With Cargo you would type `cargo run -- report --verbose`.

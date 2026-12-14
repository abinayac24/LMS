from h import ex, links

L1 = {
    "title": "Cargo Projects: new, build, run and check",
    "minutes": 45,
    "body": r"""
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
""",
    "code": [
        ex("Which build profile am I?", r"""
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
""", """
This is a debug build: overflow checks are on.
Compiled for the unix family (5 characters in the OS name).
""", r"""
- `cfg!(debug_assertions)` is evaluated at compile time. The examples in this course are compiled without `-O`,
  so the first branch runs.
- `std::env::consts::OS` and `FAMILY` are constants set for the target. In the Linux container used to check these
  examples they are `"linux"` (5 characters) and `"unix"`. On Windows you would see `windows` for both, on macOS
  `macos` and `unix`.
"""),
        ex("Reading command-line arguments", r"""
use std::env;

fn main() {
    let args: Vec<String> = env::args().collect();
    println!("Received {} extra argument(s).", args.len() - 1);
    for (i, arg) in args.iter().enumerate().skip(1) {
        println!("  {i}: {arg}");
    }
}
""", """
Received 2 extra argument(s).
  1: report
  2: --verbose
""", r"""
- `env::args()` yields the program name followed by every argument. `collect()` gathers them into a `Vec<String>`.
- The program name (index 0) is skipped with `.skip(1)`, and `args.len() - 1` does not count it.
- This run used the arguments `report --verbose`. With Cargo you would type `cargo run -- report --verbose`.
""", args=["report", "--verbose"]),
    ],
    "links": links("b_cargo", "c_first", "c_manifest", "s_args"),
}

L2 = {
    "title": "Dependencies, crates.io and Semantic Versioning",
    "minutes": 40,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- add, update and remove dependencies with `cargo add` or by editing `Cargo.toml`,
- read version requirements such as `"1.0"`, `"^1.2.3"`, `"~1.2"` and `"=1.2.3"`,
- find crates and their documentation on crates.io and docs.rs,
- turn on optional crate features and use development-only dependencies.

## Crates.io and docs.rs

The Rust community publishes open-source libraries ("crates") on **crates.io**. Every published crate's API
documentation is built automatically on **docs.rs**. Before adding a crate, look at its download count, the date of
the last release, its licence and whether its documentation is complete.

## Adding a dependency

Either run

```text
cargo add rand
```

or edit `Cargo.toml` yourself:

```toml
[dependencies]
rand = "0.8"
serde = { version = "1.0", features = ["derive"] }
```

The next `cargo build` downloads the crate and its own dependencies, compiles them once and caches the result.
`cargo remove rand` takes it out again.

## Version requirements

Cargo uses **semantic versioning**: a new MAJOR version may break your code, MINOR adds features compatibly, PATCH
fixes bugs. For versions starting with `0.`, the minor number acts as the breaking one.

| Requirement | Accepts | Notes |
|---|---|---|
| `"1.2.3"` (same as `"^1.2.3"`) | `>=1.2.3, <2.0.0` | the default: any compatible version |
| `"0.8"` | `>=0.8.0, <0.9.0` | for 0.x, the minor version is the breaking one |
| `"~1.2"` | `>=1.2.0, <1.3.0` | only patch updates |
| `"=1.2.3"` | exactly 1.2.3 | rarely needed |
| `"*"` | anything | not allowed on crates.io; avoid |

`Cargo.lock` pins the exact version chosen. `cargo update` moves to the newest versions that still satisfy the
requirements; `cargo tree` shows the whole dependency tree.

## Features and dev-dependencies

Crates can have optional **features**, switched on per project (`features = ["derive"]` above). Dependencies needed
only for tests and examples go in their own section, so they are not compiled into your program:

```toml
[dev-dependencies]
pretty_assertions = "1"
```

## An example that uses a crate

The example below uses the `rand` crate. It cannot be run as a single file with `rustc`, because `rustc` does not
download crates. Create it with Cargo instead:

```text
cargo new dice
cd dice
cargo add rand@0.8
(paste the code into src/main.rs)
cargo run
```

Its output changes on every run, because the numbers are random.

## Why the standard library is not everything

Rust keeps its standard library small and stable on purpose: random numbers, regular expressions, HTTP, JSON and
date handling live in crates (`rand`, `regex`, `reqwest`, `serde_json`, `chrono`). The second example shows what you
would have to write yourself without `rand`: a tiny *linear congruential generator*. It is deterministic (the same
seed always gives the same numbers) and is fine for a simulation exercise, but it is **not** suitable for security.

## Common mistakes

- **Using `"*"` or very old versions.** Pin a sensible requirement such as `"1"` or `"0.8"`.
- **Forgetting the feature.** `#[derive(Serialize)]` fails with "cannot find derive macro" when `serde` was added
  without `features = ["derive"]`.
- **Copying code for a different major version.** Crate APIs change between majors (for example `rand` 0.8 and 0.9).
  Check the version on docs.rs matches the one in your `Cargo.toml`.
- **Too many dependencies.** Each crate adds compile time and supply-chain risk. Prefer the standard library when
  it is enough.
""",
    "code": [
        ex("Rolling dice with the rand crate", r"""
use rand::Rng;

fn main() {
    let mut rng = rand::thread_rng();
    for roll in 1..=3 {
        let value: u8 = rng.gen_range(1..=6);
        println!("Roll {roll}: {value}");
    }
}
""", None, r"""
- `use rand::Rng;` brings the `Rng` trait into scope; its methods such as `gen_range` become available.
- `rand::thread_rng()` returns a generator seeded by the operating system.
- `gen_range(1..=6)` returns a number from 1 to 6 inclusive. The output differs on every run.
""", norun="needs crates from crates.io: create with cargo new and add the dependency (cargo add rand@0.8)"),
        ex("A deterministic pseudo-random generator with the standard library", r"""
struct Lcg {
    state: u64,
}

impl Lcg {
    fn new(seed: u64) -> Lcg {
        Lcg { state: seed }
    }

    fn next(&mut self) -> u64 {
        self.state = self.state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        self.state >> 33
    }

    fn roll(&mut self) -> u64 {
        self.next() % 6 + 1
    }
}

fn main() {
    let mut a = Lcg::new(42);
    let mut b = Lcg::new(42);
    let first: Vec<u64> = (0..5).map(|_| a.roll()).collect();
    let second: Vec<u64> = (0..5).map(|_| b.roll()).collect();
    println!("Same seed gives the same rolls: {}", first == second);
    println!("All rolls between 1 and 6: {}", first.iter().all(|r| (1..=6).contains(r)));
}
""", """
Same seed gives the same rolls: true
All rolls between 1 and 6: true
""", r"""
- `struct Lcg` stores the generator state; `impl Lcg` gives it methods (Module 7 explains both).
- `wrapping_mul` and `wrapping_add` deliberately wrap around on overflow instead of panicking, which is what this
  algorithm needs. The constants are the well-known 64-bit multiplier and increment of the PCG family.
- `self.state >> 33` keeps the higher, better-mixed bits.
- Two generators with the same seed produce identical sequences, which the program confirms instead of printing
  the numbers themselves.
"""),
    ],
    "links": links("c_deps", "docsrs", "cargo"),
}

L3 = {
    "title": "Formatting, Linting, Docs and Tests with Cargo",
    "minutes": 45,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- format code with `cargo fmt` and lint it with `cargo clippy`,
- generate documentation with `cargo doc`,
- write a unit test with `#[test]` and run it with `cargo test`,
- use `assert!`, `assert_eq!` and `assert_ne!`.

## The everyday commands

| Command | Purpose |
|---|---|
| `cargo fmt` | reformat every file in the standard style (`rustfmt`) |
| `cargo fmt --check` | only report formatting differences (used in CI) |
| `cargo clippy` | run hundreds of lints: needless clones, inefficient loops, suspicious comparisons ... |
| `cargo doc --open` | build HTML documentation for your crate and its dependencies and open it |
| `cargo test` | compile in test mode and run every test |
| `cargo bench` | run benchmarks (nightly or with a benchmarking crate) |

A typical workflow is: write code, `cargo check` often, `cargo clippy` and `cargo fmt` before committing,
`cargo test` always.

## What Clippy finds

```rust
fn main() {
    let v = vec![1, 2, 3];
    if v.len() == 0 {
        println!("empty");
    }
}
```

`cargo clippy` warns: *length comparison to zero* and suggests `v.is_empty()`. Clippy's warnings link to an
explanation page; most suggestions make code both clearer and faster.

## Unit tests

Tests live next to the code, in a module that is compiled only for `cargo test`:

```rust
pub fn celsius_to_fahrenheit(c: f64) -> f64 {
    c * 9.0 / 5.0 + 32.0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn freezing_point() {
        assert_eq!(celsius_to_fahrenheit(0.0), 32.0);
    }

    #[test]
    fn boiling_point() {
        assert_eq!(celsius_to_fahrenheit(100.0), 212.0);
    }
}
```

- `#[cfg(test)]` means "compile this module only when testing".
- `use super::*;` imports everything from the parent module so the tests can call `celsius_to_fahrenheit`.
- `#[test]` marks a function as a test. A test passes if it returns without panicking.

`cargo test` prints something like:

```text
running 2 tests
test tests::boiling_point ... ok
test tests::freezing_point ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

`cargo test freezing` runs only tests whose name contains `freezing`.

## The assertion macros

| Macro | Panics when | Message on failure |
|---|---|---|
| `assert!(cond)` | `cond` is false | the condition's source text |
| `assert_eq!(a, b)` | `a != b` | both values (`left` and `right`) |
| `assert_ne!(a, b)` | `a == b` | both values |

All three accept an optional custom message: `assert_eq!(total, 10, "total for {} was wrong", name)`.
They work in ordinary code too, not only in tests, which is how the runnable examples below check results while
still being single files.

## Documentation comments

`///` comments become the documentation of the item below; examples inside them are even compiled and run by
`cargo test` as **doc tests**:

```rust
/// Returns the larger of two numbers.
///
/// ```
/// assert_eq!(mylib::max2(3, 7), 7);
/// ```
pub fn max2(a: i32, b: i32) -> i32 {
    if a > b { a } else { b }
}
```

## Common mistakes

- **Tests that print instead of assert.** A test that only prints always passes. Assert the result.
- **Forgetting `use super::*;`.** The test module is a child module; without the import, the functions under test
  are not in scope.
- **Comparing floating-point results with `assert_eq!`.** Values like `0.1 + 0.2` are not exactly `0.3`. Compare the
  difference with a tolerance: `assert!((a - b).abs() < 1e-9)`.
- **Ignoring Clippy.** Its warnings are usually right; silence a specific lint only with a reason.
""",
    "code": [
        ex("Checking functions with assertions from main", r"""
fn celsius_to_fahrenheit(c: f64) -> f64 {
    c * 9.0 / 5.0 + 32.0
}

fn is_leap_year(year: u32) -> bool {
    (year % 4 == 0 && year % 100 != 0) || year % 400 == 0
}

fn main() {
    assert_eq!(celsius_to_fahrenheit(0.0), 32.0);
    assert_eq!(celsius_to_fahrenheit(100.0), 212.0);
    assert!((celsius_to_fahrenheit(37.0) - 98.6).abs() < 1e-9);

    assert!(is_leap_year(2024));
    assert!(!is_leap_year(1900));
    assert!(is_leap_year(2000));
    assert_ne!(is_leap_year(2023), true);

    println!("37 C = {:.1} F", celsius_to_fahrenheit(37.0));
    println!("All checks passed.");
}
""", """
37 C = 98.6 F
All checks passed.
""", r"""
- These are the same checks you would put in `#[test]` functions; here `main` runs them so the file works with plain `rustc`.
- `37.0 * 9.0 / 5.0 + 32.0` is not exactly `98.6` in binary floating point, so the third check compares with a tolerance.
- The leap-year rule: divisible by 4 but not by 100, or divisible by 400. 1900 is not a leap year, 2000 is.
- If any assertion failed, the program would stop with a panic message and a non-zero exit code before printing
  "All checks passed."
"""),
    ],
    "links": links("c_tests", "b_tests", "clippy", "rustfmt", "rustdoc", "s_assert_eq"),
}

L4 = {
    "title": "Practice: Working with Cargo Projects",
    "minutes": 45,
    "body": r"""
## Learning objectives

- Practise the Cargo workflow from creating a project to testing it.
- Write small functions and check them with assertions.
- Recognise common Cargo and test mistakes.

## Exercise 1 (beginner): create and run a project

1. Run `cargo new greeter` and open the folder in VS Code.
2. Change the message in `src/main.rs`, then run `cargo run` twice and notice that the second run does not recompile.
3. Run `cargo build --release` and find the executable under `target/release/`.

There is nothing to check here except that every command succeeds.

## Exercise 2 (beginner): arguments

Modify the argument example from the first lesson so that it greets every name given on the command line:
`cargo run -- Ana Ben` prints `Hello, Ana!` and `Hello, Ben!`. If no name is given, print `Hello, world!`.

## Exercise 3 (intermediate): a tested helper

Write `fn word_count(text: &str) -> usize` that counts whitespace-separated words, and check it with at least four
assertions (empty string, one word, several spaces between words, leading and trailing spaces). The solution uses
`split_whitespace()`, which Module 9 covers in more depth.

## Exercise 4 (advanced): version requirement checker

Write a function that decides whether a version `(major, minor, patch)` satisfies a caret requirement `^a.b.c` with
Cargo's rules: for `a > 0` the major must equal `a`; for `a == 0` major and minor must equal; and the version must be
at least `a.b.c`. Tuples compare element by element, so `(1, 4, 0) >= (1, 2, 3)` is `true`.

## Debugging exercise

A student's `Cargo.toml` is:

```toml
[package]
name = "report"
version = "0.1"
edition = "2021"

[dependencies]
serde = "1.0"
```

and `cargo build` fails twice in a row:

1. `unexpected end of input while parsing minor version number` for `version = "0.1"`. **Fix:** package versions
   must have three parts: `"0.1.0"`. (Dependency *requirements* may be shortened; the package's own version may not.)
2. After that fix, `#[derive(Serialize)]` fails with `cannot find derive macro Serialize`. **Fix:** enable the
   feature: `serde = { version = "1.0", features = ["derive"] }`.

## Real-world scenario: preparing a pull request

Your team requires that every change passes `cargo fmt --check`, `cargo clippy -- -D warnings` (warnings become
errors) and `cargo test`. Write down the three commands in the order you would run them locally and explain what
`-D warnings` changes. (Answer: formatting first because it is fastest and changes files, then Clippy, then tests;
`-D warnings` denies warnings so any lint fails the build.)
""",
    "code": [
        ex("Solution: greeting every argument", r"""
fn main() {
    let names: Vec<String> = std::env::args().skip(1).collect();
    if names.is_empty() {
        println!("Hello, world!");
    }
    for name in &names {
        println!("Hello, {name}!");
    }
}
""", """
Hello, Ana!
Hello, Ben!
""", r"""
- `.skip(1)` drops the program name before collecting.
- `names.is_empty()` checks for no arguments; `for name in &names` loops over the names without consuming the vector.
- This run used the arguments `Ana Ben`.
""", args=["Ana", "Ben"]),
        ex("Solution: a tested word counter", r"""
fn word_count(text: &str) -> usize {
    text.split_whitespace().count()
}

fn main() {
    assert_eq!(word_count(""), 0);
    assert_eq!(word_count("rust"), 1);
    assert_eq!(word_count("fast   and   safe"), 3);
    assert_eq!(word_count("  leading and trailing  "), 3);
    println!("word_count passed 4 checks");
}
""", """
word_count passed 4 checks
""", r"""
- `split_whitespace` splits on any run of spaces, tabs or newlines and never yields empty pieces, so repeated and
  surrounding spaces need no special handling.
"""),
        ex("Solution: caret requirement checker", r"""
fn satisfies_caret(version: (u64, u64, u64), req: (u64, u64, u64)) -> bool {
    let compatible = if req.0 > 0 {
        version.0 == req.0
    } else {
        version.0 == 0 && version.1 == req.1
    };
    compatible && version >= req
}

fn main() {
    let checks = [
        ((1, 4, 0), (1, 2, 3)),
        ((2, 0, 0), (1, 2, 3)),
        ((1, 2, 2), (1, 2, 3)),
        ((0, 8, 5), (0, 8, 0)),
        ((0, 9, 0), (0, 8, 0)),
    ];
    for (v, r) in checks {
        println!("{}.{}.{} matches ^{}.{}.{}: {}", v.0, v.1, v.2, r.0, r.1, r.2, satisfies_caret(v, r));
    }
}
""", """
1.4.0 matches ^1.2.3: true
2.0.0 matches ^1.2.3: false
1.2.2 matches ^1.2.3: false
0.8.5 matches ^0.8.0: true
0.9.0 matches ^0.8.0: false
""", r"""
- `version.0` reads the first element of a tuple.
- `if` is an expression in Rust: its value is assigned to `compatible`.
- `version >= req` compares tuples lexicographically, so 1.2.2 is smaller than 1.2.3.
- For 0.x versions the minor must match, so 0.9.0 does not satisfy ^0.8.0.
"""),
    ],
}

L5 = {
    "title": "Quiz: Cargo and the Rust Toolchain",
    "minutes": 20,
    "body": r"""
## Learning objectives

- Check your understanding of Cargo commands, manifests, dependencies and tests.
""",
    "quiz": [
        {"type": "mcq", "q": "Which command type-checks a project fastest without producing an executable?",
         "options": ["cargo build", "cargo run", "cargo check", "cargo test"], "answer": 2,
         "explain": "cargo check skips code generation, so it is the quickest way to see compiler errors."},
        {"type": "fill", "q": "Arguments for your program come after ____ in `cargo run ____ input.txt`.", "answer": "--",
         "explain": "Everything after `--` goes to the program; options before it are Cargo's."},
        {"type": "mcq", "q": "Which versions does the requirement `rand = \"0.8\"` accept?",
         "options": [">=0.8.0 and <1.0.0", ">=0.8.0 and <0.9.0", "exactly 0.8.0", "any version"], "answer": 1,
         "explain": "For 0.x crates the minor version is treated as breaking, so caret 0.8 means <0.9.0."},
        {"type": "truefalse", "q": "Cargo.lock records the exact versions of all dependencies used in a build.", "answer": True,
         "explain": "That is its purpose; commit it for applications to get reproducible builds."},
        {"type": "multi", "q": "Which statements about `#[cfg(test)] mod tests` are true?",
         "options": ["It is compiled only when running tests", "Its functions run every time main runs",
                     "`use super::*;` gives it access to the parent module's items", "Each test function needs #[test]"],
         "answer": [0, 2, 3], "explain": "The test module is excluded from normal builds; tests never run from main."},
        {"type": "debug", "q": "`cargo build` rejects this manifest. Why?", "code": '[package]\nname = "tool"\nversion = "1"\nedition = "2021"',
         "lang": "toml", "answer": "The package version must have three parts, e.g. \"1.0.0\".",
         "explain": "Only dependency requirements may be abbreviated; the package's own version is a full semantic version."},
        {"type": "short", "q": "Why should you never measure program speed with a debug build?",
         "answer": "Debug builds are unoptimised and include extra checks (such as overflow checks), so they can be many times slower than release builds.",
         "explain": "Use cargo run --release or cargo build --release for timing."},
        {"type": "output", "q": "What does `assert_eq!(2 + 2, 4); println!(\"ok\");` print when run in main?", "answer": "ok",
         "explain": "The assertion holds, so execution continues and prints ok. A failed assertion would panic first."},
        {"type": "mcq", "q": "Where does `cargo build --release` put the executable?",
         "options": ["target/debug/", "target/release/", "bin/", "src/release/"], "answer": 1,
         "explain": "Release artifacts go to target/release, debug ones to target/debug."},
        {"type": "truefalse", "q": "Code examples inside `///` documentation comments can be compiled and run by `cargo test`.",
         "answer": True, "explain": "They are doc tests, which keep documentation examples correct."},
    ],
}

L6 = {
    "title": "Assignment: A Tested Unit Converter",
    "minutes": 60,
    "body": r"""
## Learning objectives

- Write small, pure functions and check them systematically.
- Organise a program the way a Cargo project with tests would be organised.
""",
    "assignment": {
        "title": "Unit converter with checks",
        "brief": "Create a Cargo project `converter` with conversion functions for temperature, distance and weight. "
                 "Write the functions as you would in a library, check each with assertions (in `#[cfg(test)]` tests "
                 "in your project; the reference solution calls the same checks from `main` so it runs as one file), "
                 "and print a conversion table.",
        "requirements": [
            "Functions: `c_to_f`, `f_to_c`, `km_to_miles`, `miles_to_km`, `kg_to_lb`, `lb_to_kg`, all taking and returning `f64`.",
            "Use the factors 1 mile = 1.609344 km and 1 kg = 2.20462262 lb.",
            "At least two checks per function, including a round trip (`f_to_c(c_to_f(x))` gives back `x`) with a tolerance.",
            "Print a table of 0, 10, 25 and 100 converted with each function, with two decimals, in aligned columns.",
            "No compiler warnings; `cargo clippy` clean in your project.",
        ],
        "rubric": [("Correct conversion functions", 30), ("Meaningful checks including round trips and tolerance", 25),
                   ("Table output aligned and correctly rounded", 20), ("Project structure (Cargo, tests module) and no warnings", 15),
                   ("Code clarity and naming", 10)],
        "hints": ["Write a helper `fn close(a: f64, b: f64) -> bool { (a - b).abs() < 1e-9 }`.",
                  "Loop over an array of inputs: `for x in [0.0, 10.0, 25.0, 100.0]`."],
        "solution": ex("Unit converter", r"""
const KM_PER_MILE: f64 = 1.609344;
const LB_PER_KG: f64 = 2.20462262;

fn c_to_f(c: f64) -> f64 { c * 9.0 / 5.0 + 32.0 }
fn f_to_c(f: f64) -> f64 { (f - 32.0) * 5.0 / 9.0 }
fn km_to_miles(km: f64) -> f64 { km / KM_PER_MILE }
fn miles_to_km(mi: f64) -> f64 { mi * KM_PER_MILE }
fn kg_to_lb(kg: f64) -> f64 { kg * LB_PER_KG }
fn lb_to_kg(lb: f64) -> f64 { lb / LB_PER_KG }

fn close(a: f64, b: f64) -> bool {
    (a - b).abs() < 1e-9
}

fn run_checks() -> usize {
    let checks = [
        close(c_to_f(100.0), 212.0),
        close(c_to_f(-40.0), -40.0),
        close(f_to_c(32.0), 0.0),
        close(f_to_c(c_to_f(21.5)), 21.5),
        close(miles_to_km(1.0), 1.609344),
        close(km_to_miles(miles_to_km(26.2)), 26.2),
        close(km_to_miles(0.0), 0.0),
        close(kg_to_lb(1.0), 2.20462262),
        close(lb_to_kg(kg_to_lb(70.0)), 70.0),
        close(lb_to_kg(0.0), 0.0),
        close(miles_to_km(km_to_miles(5.0)), 5.0),
        close(c_to_f(f_to_c(98.6)), 98.6),
    ];
    for (i, ok) in checks.iter().enumerate() {
        assert!(*ok, "check {} failed", i + 1);
    }
    checks.len()
}

fn main() {
    let passed = run_checks();
    println!("{passed} checks passed");
    println!("{:>6} {:>8} {:>8} {:>8} {:>8} {:>8} {:>8}", "x", "C->F", "F->C", "km->mi", "mi->km", "kg->lb", "lb->kg");
    for x in [0.0, 10.0, 25.0, 100.0] {
        println!("{:>6.2} {:>8.2} {:>8.2} {:>8.2} {:>8.2} {:>8.2} {:>8.2}",
                 x, c_to_f(x), f_to_c(x), km_to_miles(x), miles_to_km(x), kg_to_lb(x), lb_to_kg(x));
    }
}
""", """
12 checks passed
     x     C->F     F->C   km->mi   mi->km   kg->lb   lb->kg
  0.00    32.00   -17.78     0.00     0.00     0.00     0.00
 10.00    50.00   -12.22     6.21    16.09    22.05     4.54
 25.00    77.00    -3.89    15.53    40.23    55.12    11.34
100.00   212.00    37.78    62.14   160.93   220.46    45.36
""", r"""
- `const` defines named constants; their type must be written out.
- Each conversion is a one-line function; Rust allows the whole body on one line.
- `run_checks` collects the boolean results in an array and asserts each one, naming the failing check.
- Values: f_to_c(10) = -22 x 5 / 9 = -12.22; km_to_miles(10) = 6.2137; lb_to_kg(25) = 11.3398; kg_to_lb(25) = 55.1156.
- In your Cargo project, move each check into a `#[test]` function inside `#[cfg(test)] mod tests`.
"""),
    },
}

MODULE = {
    "title": "Cargo and the Rust Toolchain",
    "description": "Cargo projects and manifests, dependencies and semantic versioning, formatting, linting, "
                   "documentation and unit tests.",
    "sections": [
        {"title": "Concepts", "description": "Building, running, depending on crates and testing with Cargo.", "lessons": [L1, L2, L3]},
        {"title": "Practice", "description": "Exercises on the Cargo workflow.", "lessons": [L4]},
        {"title": "Assessment", "description": "Quiz and assignment for Module 2.", "lessons": [L5, L6]},
    ],
}

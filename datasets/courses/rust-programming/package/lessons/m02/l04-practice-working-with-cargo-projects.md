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

#### Example: Solution: greeting every argument

```rust
fn main() {
    let names: Vec<String> = std::env::args().skip(1).collect();
    if names.is_empty() {
        println!("Hello, world!");
    }
    for name in &names {
        println!("Hello, {name}!");
    }
}
```

Expected output:

```text
Hello, Ana!
Hello, Ben!
```

- `.skip(1)` drops the program name before collecting.
- `names.is_empty()` checks for no arguments; `for name in &names` loops over the names without consuming the vector.
- This run used the arguments `Ana Ben`.

#### Example: Solution: a tested word counter

```rust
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
```

Expected output:

```text
word_count passed 4 checks
```

- `split_whitespace` splits on any run of spaces, tabs or newlines and never yields empty pieces, so repeated and
  surrounding spaces need no special handling.

#### Example: Solution: caret requirement checker

```rust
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
```

Expected output:

```text
1.4.0 matches ^1.2.3: true
2.0.0 matches ^1.2.3: false
1.2.2 matches ^1.2.3: false
0.8.5 matches ^0.8.0: true
0.9.0 matches ^0.8.0: false
```

- `version.0` reads the first element of a tuple.
- `if` is an expression in Rust: its value is assigned to `compatible`.
- `version >= req` compares tuples lexicographically, so 1.2.2 is smaller than 1.2.3.
- For 0.x versions the minor must match, so 0.9.0 does not satisfy ^0.8.0.

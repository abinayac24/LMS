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

#### Example: Formatting a small report

```rust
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
```

Expected output:

```text
Hello, Rust!
7 x Widget at 3.50 each
[Widget    ] [     7] [  ok   ]
Code: 00042  hex: ff  binary: 101
Total: 24.50
Debug view of the name: "Widget"
Braces are written as {}
```

- Line 2: `{:.2}` prints `3.5` as `3.50`.
- Line 3: `{:<10}` pads `Widget` (6 characters) with 4 spaces on the right; `{:>6}` puts 5 spaces before `7`;
  `{:^7}` centres `ok` in 7 characters: 5 spaces are split 2 left and 3 right (the extra space goes right).
- Line 4: `{:05}` pads 42 with zeros to five digits; `{:x}` is hexadecimal (`ff`); `{:b}` is binary (`101`).
- `quantity as f64 * price` converts the integer before multiplying: 7.0 x 3.5 = 24.5.
- `{:?}` prints the string with quotes, which is useful when debugging (you see empty strings and spaces clearly).
- `{{}}` prints literal braces.

#### Example: Captured identifiers, print! and format!

```rust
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
```

Expected output:

```text
Rust 1.0 was released in 2015.
Counting: 1 2 3
[        Rust]
[       right]
```

- `format!` works like `println!` but returns the text as a `String`, stored in `summary`.
- `{language}` captures the variable directly from the surrounding scope (available since Rust 1.58).
- `print!` does not add a newline; `println!()` with no arguments ends the line. Note the trailing space after `3`.
- `{language:>width$}` takes the width from the variable `width`; `{:>1$}` takes it from positional argument 1.
  Both right-align in 12 characters.

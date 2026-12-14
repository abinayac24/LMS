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

#### Example: Checking functions with assertions from main

```rust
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
```

Expected output:

```text
37 C = 98.6 F
All checks passed.
```

- These are the same checks you would put in `#[test]` functions; here `main` runs them so the file works with plain `rustc`.
- `37.0 * 9.0 / 5.0 + 32.0` is not exactly `98.6` in binary floating point, so the third check compares with a tolerance.
- The leap-year rule: divisible by 4 but not by 100, or divisible by 400. 1900 is not a leap year, 2000 is.
- If any assertion failed, the program would stop with a panic message and a non-zero exit code before printing
  "All checks passed."

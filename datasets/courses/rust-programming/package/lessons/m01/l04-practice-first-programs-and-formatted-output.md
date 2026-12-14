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

#### Example: Solution: a table of squares

```rust
fn main() {
    println!("{:>4}{:>4}{:>4}", "n", "n^2", "n^3");
    for n in 1..=5 {
        println!("{:>4}{:>4}{:>4}", n, n * n, n * n * n);
    }
}
```

Expected output:

```text
   n n^2 n^3
   1   1   1
   2   4   8
   3   9  27
   4  16  64
   5  25 125
```

- Each column is `{:>4}`: right-aligned in four characters, so numbers line up on their last digit.
- The header uses the same widths so the titles sit above their columns.

#### Example: Solution: a receipt

```rust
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
```

Expected output:

```text
Pencil      3    1.35
Notebook    2    5.98
Eraser      1    0.80
---------------------
TOTAL            8.13
```

- `let (a, qa, pa) = (...)` creates three variables at once from a *tuple* (Module 3).
- `{:>8.2}` combines width 8, right alignment and two decimals.
- `"-".repeat(21)` builds a string of 21 dashes, the width of one receipt line (10 + 3 + 8).
- 1.35 + 5.98 + 0.80 = 8.13.

#### Example: Solution: number bases

```rust
fn main() {
    for n in [10, 64, 255] {
        println!("{:>3} = {:08b} = {:o} (octal) = {:#X}", n, n, n, n);
    }
}
```

Expected output:

```text
 10 = 00001010 = 12 (octal) = 0xA
 64 = 01000000 = 100 (octal) = 0x40
255 = 11111111 = 377 (octal) = 0xFF
```

- `{:08b}` prints binary padded with zeros to eight digits.
- `{:o}` is octal: 10 = 1x8 + 2 = `12`, 64 = `100`, 255 = 3x64 + 7x8 + 7 = `377`.
- `{:#X}` is upper-case hexadecimal; the `#` adds the `0x` prefix.

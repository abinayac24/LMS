## Learning objectives

By the end of this lesson you will be able to:

- choose between Rust's integer types and write integer literals in several bases,
- explain what happens on integer overflow and use checked, wrapping and saturating arithmetic,
- use `f64`, `bool` and `char` correctly,
- convert between numeric types with `as`, `From`/`Into` and `try_from`.

## Integer types

| Signed | Unsigned | Size | Range (signed) |
|---|---|---|---|
| `i8` | `u8` | 8 bits | -128 to 127 (u8: 0 to 255) |
| `i16` | `u16` | 16 bits | -32,768 to 32,767 |
| `i32` | `u32` | 32 bits | about -2.1 billion to 2.1 billion |
| `i64` | `u64` | 64 bits | about -9.2 x 10^18 to 9.2 x 10^18 |
| `i128` | `u128` | 128 bits | very large |
| `isize` | `usize` | pointer size (64 bits on 64-bit machines) | used for indexes and lengths |

If you do not specify a type, an integer literal is `i32`. Indexes and `.len()` results are `usize`.

Literals: `1_000_000` (underscores for readability), `0xff` (hex), `0o77` (octal), `0b1010` (binary),
`b'A'` (a `u8` byte), and a suffix fixes the type: `255u8`, `10_i64`.

## Overflow

What is `255u8 + 1`? Rust does not quietly produce garbage:

- In a **debug** build an overflowing operation **panics** (stops the program with an error message).
- In a **release** build it wraps around (two's complement) unless you enable overflow checks.

When overflow is possible, say what you want explicitly:

| Method | `250u8.method(10)` | Meaning |
|---|---|---|
| `checked_add` | `None` | returns `Option`: `Some(result)` or `None` on overflow |
| `wrapping_add` | `4` | wraps around modulo 256 |
| `saturating_add` | `255` | stays at the maximum (or minimum) |
| `overflowing_add` | `(4, true)` | the wrapped result plus an overflow flag |

Integer division truncates toward zero (`7 / 2 == 3`, `-7 / 2 == -3`), `%` is the remainder, and dividing an
integer by zero always panics.

## Floating-point types

`f64` (the default) and `f32` follow IEEE-754. They cannot represent most decimal fractions exactly:
`0.1 + 0.2` is `0.30000000000000004`. Compare floats with a tolerance, and never use them for money (use integer
cents instead). Useful methods: `sqrt`, `powi`, `powf`, `abs`, `round`, `floor`, `ceil`, `min`, `max`.
Dividing a float by zero gives `inf` or `NaN`, not a panic.

## Booleans

`bool` has two values, `true` and `false`, and takes one byte. Conditions in `if` and `while` must be `bool`:
`if count { ... }` with an integer `count` does not compile. Write `if count != 0`.

Operators: `&&` (and), `||` (or), `!` (not). `&&` and `||` short-circuit: the right side is evaluated only when needed.

## Characters

`char` is written with single quotes (`'a'`, `'é'`, `'中'`, `'🦀'`) and holds one **Unicode scalar value** in four
bytes. Useful methods: `is_alphabetic`, `is_numeric`, `is_whitespace`, `to_ascii_uppercase`, `to_digit(10)`.
A `char` is not a one-character string: `"a"` is a `&str`, `'a'` is a `char`.

## Converting between types

Rust never converts numbers implicitly; you must ask:

| Conversion | Example | Behaviour |
|---|---|---|
| `as` | `300i32 as u8` | always compiles; may truncate (gives 44) or lose precision |
| `From`/`into` | `let big: i64 = small.into();` | only for conversions that can never fail (widening) |
| `try_from` | `u8::try_from(300)` | returns `Result`: `Err` if the value does not fit |
| float to int with `as` | `3.99_f64 as i32` | truncates toward zero (3); saturates at the type's limits |

Prefer `into()` and `try_from` over `as` for integers: they make data loss impossible to miss.

## Common mistakes

- **Mixing types in arithmetic.** `let avg = total / count;` fails when `total` is `f64` and `count` is `usize`.
  Convert: `total / count as f64`.
- **Assuming wrap-around.** Debug builds panic on overflow; release builds wrap. Use the explicit methods.
- **Using `as` for narrowing without thinking.** `1000 as u8` is 232. Use `u8::try_from(1000)`.
- **Comparing floats with `==`.** Use a tolerance.
- **Confusing `'x'` and `"x"`.**

#### Example: Integer types, overflow handling and conversions

```rust
fn main() {
    let small: u8 = 250;
    println!("u8 range: {} to {}", u8::MIN, u8::MAX);
    println!("i32 max: {}", i32::MAX);
    println!("checked:    {:?}", small.checked_add(10));
    println!("checked ok: {:?}", small.checked_add(5));
    println!("wrapping:   {}", small.wrapping_add(10));
    println!("saturating: {}", small.saturating_add(10));
    println!("overflowing: {:?}", small.overflowing_add(10));

    println!("7 / 2 = {}, -7 / 2 = {}, 7 % 3 = {}", 7 / 2, -7 / 2, 7 % 3);
    println!("literals: {} {} {} {}", 1_000_000, 0xff, 0o17, 0b1010);

    let wide: i64 = i64::from(small);
    let narrowed = 300i32 as u8;
    println!("widened: {wide}, 300 as u8: {narrowed}");
    println!("u8::try_from(300): {:?}", u8::try_from(300i32).is_err());
    println!("3.99 as i32: {}", 3.99_f64 as i32);
}
```

Expected output:

```text
u8 range: 0 to 255
i32 max: 2147483647
checked:    None
checked ok: Some(255)
wrapping:   4
saturating: 255
overflowing: (4, true)
7 / 2 = 3, -7 / 2 = -3, 7 % 3 = 1
literals: 1000000 255 15 10
widened: 250, 300 as u8: 44
u8::try_from(300): true
3.99 as i32: 3
```

- `u8::MIN`, `u8::MAX` and `i32::MAX` are associated constants of each integer type.
- `checked_add` returns an `Option`: `None` when 250 + 10 does not fit, `Some(255)` when it does.
- `wrapping_add(10)` gives (250 + 10) mod 256 = 4; `saturating_add` stops at 255.
- Integer division truncates toward zero; `-7 / 2` is `-3`.
- `0o17` is octal 15 and `0b1010` is binary 10.
- `i64::from` widens losslessly. `300 as u8` keeps only the low 8 bits: 300 - 256 = 44.
- `u8::try_from(300)` returns an `Err`, so `is_err()` is `true`.
- `as` from float to integer truncates: 3.99 becomes 3.

#### Example: Floats, booleans and characters

```rust
fn main() {
    let a = 0.1 + 0.2;
    println!("0.1 + 0.2 = {a}");
    println!("equal to 0.3? {}", a == 0.3);
    println!("close to 0.3? {}", (a - 0.3).abs() < 1e-12);

    let radius = 2.0_f64;
    let area = std::f64::consts::PI * radius.powi(2);
    println!("area = {:.3}, sqrt(2) = {:.4}", area, 2.0_f64.sqrt());
    println!("rounding 2.5: round={} floor={} ceil={}", 2.5_f64.round(), 2.5_f64.floor(), 2.5_f64.ceil());
    println!("1.0 / 0.0 = {}", 1.0_f64 / 0.0);

    let logged_in = true;
    let is_admin = false;
    println!("can edit: {}", logged_in && is_admin);
    println!("can view: {}", logged_in || is_admin);

    let letters = ['R', 'u', '7', ' ', 'é'];
    for c in letters {
        println!("{:?}: alphabetic={} numeric={} upper={}", c, c.is_alphabetic(), c.is_numeric(), c.to_uppercase());
    }
    println!("digit value of '7': {:?}", '7'.to_digit(10));
}
```

Expected output:

```text
0.1 + 0.2 = 0.30000000000000004
equal to 0.3? false
close to 0.3? true
area = 12.566, sqrt(2) = 1.4142
rounding 2.5: round=3 floor=2 ceil=3
1.0 / 0.0 = inf
can edit: false
can view: true
'R': alphabetic=true numeric=false upper=R
'u': alphabetic=true numeric=false upper=U
'7': alphabetic=false numeric=true upper=7
' ': alphabetic=false numeric=false upper=
'é': alphabetic=true numeric=false upper=É
digit value of '7': Some(7)
```

- Floating-point arithmetic is approximate; the comparison with a tolerance is the reliable test.
- `powi(2)` raises to an integer power; PI x 4 = 12.566.
- `round` rounds half away from zero, so 2.5 becomes 3. Whole floats print without a decimal point (`3`, `2`).
- Float division by zero yields `inf` rather than panicking.
- `to_uppercase()` works on any Unicode letter, including `é`; for a space it returns the space itself.
- `to_digit(10)` returns `Some(7)` for `'7'` and `None` for non-digits.

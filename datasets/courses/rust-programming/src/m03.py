from h import ex, fail, links

L1 = {
    "title": "Variables, Mutability, Constants and Shadowing",
    "minutes": 45,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- declare variables with `let` and explain why they are immutable by default,
- make a variable mutable with `mut` and know when to do so,
- declare constants and statics and choose between `const`, `static` and `let`,
- use shadowing to reuse a name, and explain how it differs from mutation.

## Immutable by default

```rust
let score = 10;
```

`let` binds the name `score` to the value `10`. In Rust that binding is **immutable**: once set, the value cannot
change. Trying to assign again is a compile-time error (error code E0384), as the second example below shows.

Why default to immutability? Most values in a program never need to change after they are computed. When the
compiler knows a value cannot change, you can read any part of the code without wondering whether something
modified it elsewhere, and the compiler can enforce safe sharing between threads (Module 15).

## Opting into mutation with `mut`

```rust
let mut count = 0;
count += 1;
```

`mut` is part of the binding: it says "this name may be reassigned or modified". Use it when a value really
changes, such as a counter or an accumulator. If you write `mut` but never modify the variable, the compiler warns
`variable does not need to be mutable`.

## Declaring now, assigning later

A variable may be declared without a value as long as it is assigned exactly once before it is used:

```rust
let grade;
if score >= 50 { grade = "pass"; } else { grade = "fail"; }
```

The compiler tracks every path through the code and rejects any use of a possibly-uninitialised variable. Rust has
no "undefined" or garbage values.

## Constants

```rust
const MAX_PLAYERS: u32 = 8;
const SECONDS_PER_DAY: u64 = 24 * 60 * 60;
```

| | `let` | `const` | `static` |
|---|---|---|---|
| Can be `mut`? | yes | never | only with `unsafe` |
| Type annotation | optional | required | required |
| Value | computed at run time | computed at compile time | computed at compile time |
| Scope | the block | anywhere, including global | anywhere, including global |
| Memory | a variable | inlined where used | one fixed address for the whole program |
| Naming style | `snake_case` | `SCREAMING_SNAKE_CASE` | `SCREAMING_SNAKE_CASE` |

Use `const` for fixed values such as limits and conversion factors. `static` is needed only when a value must have a
single address for the whole run; you will rarely need it.

## Shadowing

You may declare a **new** variable with the same name as an earlier one:

```rust
let input = "42";
let input: i32 = input.parse().unwrap();
let input = input * 2;
```

Each `let` creates a fresh variable that *shadows* the previous one. This is different from `mut`:

- The new variable can have a **different type** (here `&str` becomes `i32`). With `mut` the type is fixed.
- Each shadowed value is still immutable unless declared `mut`.
- Shadowing inside a block `{ }` ends at the block's closing brace; the outer variable is visible again.

Shadowing is idiomatic for transformations of the same piece of data (raw text, then parsed number, then
validated value), so you do not need names like `input_str`, `input_num`.

## Naming conventions

- Variables and functions: `snake_case` (`total_price`).
- Types (structs, enums, traits): `UpperCamelCase` (`ShoppingCart`).
- Constants and statics: `SCREAMING_SNAKE_CASE`.
- A leading underscore (`_unused`) tells the compiler that a variable is intentionally unused, which silences
  the unused-variable warning.

## Common mistakes

- **Reassigning an immutable variable** (E0384). Add `mut` only if the value really should change; otherwise use
  shadowing or a new name.
- **Adding `mut` everywhere.** It hides intent and produces warnings when not needed.
- **Expecting shadowing in a block to change the outer variable.** It does not: a new variable is created and
  dropped at the end of the block.
- **Writing `const` without a type.** `const LIMIT = 5;` fails; write `const LIMIT: u32 = 5;`.
""",
    "code": [
        ex("Mutability, constants and shadowing", r"""
const MAX_LEVEL: u32 = 3;

fn main() {
    let name = "Ada";
    let mut level = 1;
    println!("{name} starts at level {level}");

    while level < MAX_LEVEL {
        level += 1;
        println!("{name} reached level {level}");
    }

    let points = "120";
    let points: u32 = points.parse().unwrap();
    let points = points + 30;
    println!("Points after bonus: {points}");

    let message = "outer";
    {
        let message = "inner";
        println!("In the block: {message}");
    }
    println!("After the block: {message}");
}
""", """
Ada starts at level 1
Ada reached level 2
Ada reached level 3
Points after bonus: 150
In the block: inner
After the block: outer
""", r"""
- `const MAX_LEVEL: u32 = 3;` is a global constant with an explicit type.
- `let mut level = 1;` can be changed; `level += 1` adds one each time the `while` loop runs (Module 4).
- `points` is shadowed twice: first a string slice, then a parsed `u32`, then the value plus 30. `parse().unwrap()`
  converts text to a number and stops the program if the text is not a number (Module 10 handles this properly).
- The inner `message` exists only inside the braces; after the block the outer one is visible again.
"""),
        fail("Assigning twice to an immutable variable", r"""
fn main() {
    let total = 10;
    println!("Total: {total}");
    total = 20;
    println!("Total: {total}");
}
""", "error[E0384]: cannot assign twice to immutable variable `total`", r"""
- `total` was declared without `mut`, so the assignment on line 4 is rejected at compile time.
- The compiler's help text suggests the fix: `let mut total = 10;`. If the new value is really a different
  quantity, shadowing (`let total = 20;`) or a new name is clearer.
"""),
    ],
    "links": links("b_vars", "v_traversy"),
}

L2 = {
    "title": "Scalar Types: Integers, Floats, Booleans and Characters",
    "minutes": 50,
    "body": r"""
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
""",
    "code": [
        ex("Integer types, overflow handling and conversions", r"""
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
""", """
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
""", r"""
- `u8::MIN`, `u8::MAX` and `i32::MAX` are associated constants of each integer type.
- `checked_add` returns an `Option`: `None` when 250 + 10 does not fit, `Some(255)` when it does.
- `wrapping_add(10)` gives (250 + 10) mod 256 = 4; `saturating_add` stops at 255.
- Integer division truncates toward zero; `-7 / 2` is `-3`.
- `0o17` is octal 15 and `0b1010` is binary 10.
- `i64::from` widens losslessly. `300 as u8` keeps only the low 8 bits: 300 - 256 = 44.
- `u8::try_from(300)` returns an `Err`, so `is_err()` is `true`.
- `as` from float to integer truncates: 3.99 becomes 3.
"""),
        ex("Floats, booleans and characters", r"""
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
""", """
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
""", r"""
- Floating-point arithmetic is approximate; the comparison with a tolerance is the reliable test.
- `powi(2)` raises to an integer power; PI x 4 = 12.566.
- `round` rounds half away from zero, so 2.5 becomes 3. Whole floats print without a decimal point (`3`, `2`).
- Float division by zero yields `inf` rather than panicking.
- `to_uppercase()` works on any Unicode letter, including `é`; for a space it returns the space itself.
- `to_digit(10)` returns `Some(7)` for `'7'` and `None` for non-digits.
"""),
    ],
    "links": links("b_types", "reference"),
}

L3 = {
    "title": "Compound Types: Tuples, Arrays and Type Inference",
    "minutes": 45,
    "body": r"""
## Learning objectives

By the end of this lesson you will be able to:

- create tuples, access their elements and destructure them,
- create fixed-size arrays, index them safely and iterate over them,
- explain the unit type `()`,
- understand how type inference works and when you must annotate types.

## Tuples

A tuple groups a fixed number of values that may have **different** types:

```rust
let point: (i32, i32) = (3, -4);
let record = ("Ada", 36, true);      // (&str, i32, bool)
```

Access elements with `.0`, `.1`, ... or **destructure** the tuple into variables:

```rust
let (name, age, active) = record;
```

Functions often return tuples to give back several values at once (`fn min_max(...) -> (i32, i32)`).

The empty tuple `()` is called **unit**. It is the value of expressions that produce nothing useful, such as a
function with no return type, and it is what `println!` returns.

## Arrays

An array holds a fixed number of values of the **same** type, stored next to each other:

```rust
let days = ["Mon", "Tue", "Wed"];     // type [&str; 3]
let zeros = [0; 5];                   // [0, 0, 0, 0, 0]
let grid: [[u8; 3]; 2] = [[1, 2, 3], [4, 5, 6]];
```

| Operation | Syntax | Notes |
|---|---|---|
| index | `days[0]` | index must be `usize`; out of range panics |
| safe access | `days.get(5)` | returns `Option`: `None` when out of range |
| length | `days.len()` | known at compile time |
| iterate | `for d in days` or `for d in &days` | |
| with index | `for (i, d) in days.iter().enumerate()` | |
| contains | `days.contains(&"Tue")` | |
| sort | `arr.sort()` | needs `let mut arr` |

The length is part of the type: `[i32; 3]` and `[i32; 4]` are different types. For a list whose length changes
at run time use a `Vec` (Module 9).

## Bounds checking

Reading `days[10]` from a three-element array is never "undefined behaviour" in Rust. If the index is a constant,
the compiler rejects it; otherwise the program **panics** with `index out of bounds: the len is 3 but the index is 10`.
When the index comes from user input, use `.get(i)` and handle `None`.

## Type inference

Rust infers most types from how values are used:

```rust
let x = 5;              // i32 by default
let y = 2.0;            // f64 by default
let mut v = Vec::new(); // element type unknown ...
v.push(10u8);           // ... now known: Vec<u8>
```

You must annotate when the compiler cannot decide, for example when parsing: `let n: i64 = "42".parse().unwrap();`
or `"42".parse::<i64>()`. Function parameters and return types are always written out; this keeps errors local and
signatures readable.

## Common mistakes

- **Indexing with a signed integer.** `arr[i]` with `i: i32` does not compile; indexes are `usize`. Declare the
  index as `usize` or convert with `as usize` after checking it is not negative.
- **Expecting arrays to grow.** Arrays have a fixed size. Use `Vec<T>` for growing lists.
- **Large tuples.** `(String, String, u32, bool, f64)` is hard to read. A struct with named fields (Module 7) is better.
- **Ambiguous `parse`.** `"5".parse().unwrap()` without a target type fails with `type annotations needed`.
""",
    "code": [
        ex("Tuples and destructuring", r"""
fn min_max(values: [i32; 5]) -> (i32, i32) {
    let mut lo = values[0];
    let mut hi = values[0];
    for v in values {
        if v < lo {
            lo = v;
        }
        if v > hi {
            hi = v;
        }
    }
    (lo, hi)
}

fn main() {
    let employee = ("Grace", 42, 5150.75);
    println!("{} is {} years old", employee.0, employee.1);

    let (name, _, salary) = employee;
    println!("{name} earns {salary:.2}");

    let (lo, hi) = min_max([7, -3, 12, 0, 5]);
    println!("min = {lo}, max = {hi}, range = {}", hi - lo);

    let nothing = ();
    println!("unit value: {:?}", nothing);
}
""", """
Grace is 42 years old
Grace earns 5150.75
min = -3, max = 12, range = 15
unit value: ()
""", r"""
- `employee.0` and `employee.1` read tuple fields by position.
- `let (name, _, salary) = employee;` destructures the tuple; `_` ignores the age.
- `min_max` returns two values as a tuple; the caller destructures them into `lo` and `hi`.
- `()` is the unit value; `{:?}` prints it as `()`.
"""),
        ex("Arrays, safe access and iteration", r"""
fn main() {
    let temps = [18.5, 21.0, 19.25, 23.5, 20.0];
    let days = ["Mon", "Tue", "Wed", "Thu", "Fri"];

    let mut total = 0.0;
    for (i, t) in temps.iter().enumerate() {
        println!("{:<3} {:>6.2}", days[i], t);
        total += t;
    }
    println!("average: {:.2}", total / temps.len() as f64);

    let index = 7;
    match days.get(index) {
        Some(day) => println!("day {index} is {day}"),
        None => println!("there is no day {index}"),
    }

    let mut scores = [40, 95, 72, 88];
    scores.sort();
    println!("sorted: {:?}", scores);
    println!("contains 72? {}", scores.contains(&72));

    let grid = [[1, 2, 3], [4, 5, 6]];
    println!("grid[1][2] = {}, rows = {}, cols = {}", grid[1][2], grid.len(), grid[0].len());
}
""", """
Mon  18.50
Tue  21.00
Wed  19.25
Thu  23.50
Fri  20.00
average: 20.45
there is no day 7
sorted: [40, 72, 88, 95]
contains 72? true
grid[1][2] = 6, rows = 2, cols = 3
""", r"""
- `temps.iter().enumerate()` yields `(index, &value)` pairs; `total += t` works because adding a `&f64` to an `f64` is supported.
- The sum is 102.25; divided by 5 that is 20.45.
- `days.get(7)` returns `None` instead of panicking; `match` handles both cases (Module 8 covers `match`).
- `sort` needs a mutable array; `{:?}` prints the whole array.
- `contains` takes a reference to the value to look for, hence `&72`.
"""),
    ],
    "links": links("b_types", "s_slice"),
}

L4 = {
    "title": "Practice: Variables and Data Types",
    "minutes": 50,
    "body": r"""
## Learning objectives

- Choose appropriate types for real data and convert between them safely.
- Use tuples and arrays to organise small data sets.
- Fix type and mutability errors from compiler messages.

## Exercise 1 (beginner): personal record

Store a person's name, age (`u8`), height in metres (`f64`) and whether they are a student (`bool`) in a tuple and
print each field. Then destructure it into four variables.

## Exercise 2 (beginner): seconds to time

Convert 98,765 seconds into days, hours, minutes and seconds using integer division and remainder. Use `const`
values for seconds per minute, hour and day.

## Exercise 3 (intermediate): safe percentage

Given a number of correct answers (`u32`) and a total (`u32`), compute the percentage as `f64` with one decimal.
Handle a total of zero without dividing by zero.

## Exercise 4 (advanced): byte statistics

Given an array of `u8` sensor readings, compute the sum without overflow (the sum of many `u8` values exceeds 255),
the average with two decimals, and the count of readings above 200. Use `u32::from` to widen each value.

## Debugging exercise

```rust
fn main() {
    let readings = [12, 15, 9];
    let count = readings.len();
    let sum = 0;
    for r in readings {
        sum += r;
    }
    let avg = sum / count;
    println!("{avg}");
}
```

**What is wrong:**

1. `sum` is not `mut`, so `sum += r` fails with E0384. Write `let mut sum = 0;`.
2. `sum` is an `i32` and `count` is a `usize`; `sum / count` fails with `mismatched types` (E0308). Convert, and
   because an average is usually fractional, use floats: `sum as f64 / count as f64`.

## Real-world scenario: currency without floating point

A shop stores prices as integer cents (`u64`) to avoid rounding errors. Write a program that adds three prices
(1999, 250 and 1), applies 8 % tax rounded to the nearest cent using integer arithmetic only, and prints the
result as euros and cents (`24.30 EUR`). The solution shows the technique: `(amount * 8 + 50) / 100` rounds to the
nearest cent.
""",
    "code": [
        ex("Solution: seconds to days, hours, minutes and seconds", r"""
const SECS_PER_MIN: u64 = 60;
const SECS_PER_HOUR: u64 = 60 * SECS_PER_MIN;
const SECS_PER_DAY: u64 = 24 * SECS_PER_HOUR;

fn main() {
    let total: u64 = 98_765;
    let days = total / SECS_PER_DAY;
    let hours = total % SECS_PER_DAY / SECS_PER_HOUR;
    let minutes = total % SECS_PER_HOUR / SECS_PER_MIN;
    let seconds = total % SECS_PER_MIN;
    println!("{total} s = {days} d {hours:02}:{minutes:02}:{seconds:02}");
}
""", """
98765 s = 1 d 03:26:05
""", r"""
- Constants can be built from other constants at compile time.
- 98,765 / 86,400 = 1 day; the remainder 12,365 s is 3 hours (10,800 s), leaving 1,565 s = 26 minutes and 5 seconds.
- `{hours:02}` pads to two digits.
"""),
        ex("Solution: safe percentage and byte statistics", r"""
fn percentage(correct: u32, total: u32) -> f64 {
    if total == 0 {
        0.0
    } else {
        f64::from(correct) * 100.0 / f64::from(total)
    }
}

fn main() {
    println!("{:.1}%", percentage(17, 20));
    println!("{:.1}%", percentage(2, 3));
    println!("{:.1}%", percentage(0, 0));

    let readings: [u8; 6] = [200, 255, 180, 240, 90, 201];
    let mut sum: u32 = 0;
    let mut high = 0;
    for r in readings {
        sum += u32::from(r);
        if r > 200 {
            high += 1;
        }
    }
    println!("sum = {sum}, average = {:.2}, above 200 = {high}", f64::from(sum) / readings.len() as f64);
}
""", """
85.0%
66.7%
0.0%
sum = 1166, average = 194.33, above 200 = 3
""", r"""
- `f64::from(u32)` is a lossless conversion; a total of zero returns 0.0 instead of dividing.
- Each `u8` is widened to `u32` before adding, so the sum 1166 cannot overflow.
- 255, 240 and 201 are above 200 (200 itself is not), so the count is 3. 1166 / 6 = 194.33.
"""),
        ex("Solution: tax on integer cents", r"""
fn main() {
    let prices: [u64; 3] = [1999, 250, 1];
    let mut subtotal = 0;
    for p in prices {
        subtotal += p;
    }
    let tax = (subtotal * 8 + 50) / 100;
    let total = subtotal + tax;
    println!("subtotal {}.{:02} EUR", subtotal / 100, subtotal % 100);
    println!("tax      {}.{:02} EUR", tax / 100, tax % 100);
    println!("total    {}.{:02} EUR", total / 100, total % 100);
}
""", """
subtotal 22.50 EUR
tax      1.80 EUR
total    24.30 EUR
""", r"""
- All amounts are whole cents, so additions are exact.
- 2250 x 8 = 18000; adding 50 before dividing by 100 rounds to the nearest cent: 180 cents.
- `/ 100` gives euros, `% 100` the cents, padded to two digits.
"""),
    ],
}

L5 = {
    "title": "Quiz: Variables and Data Types",
    "minutes": 20,
    "body": r"""
## Learning objectives

- Check your understanding of bindings, mutability, scalar and compound types and conversions.
""",
    "quiz": [
        {"type": "mcq", "q": "What is the type of `let n = 7;` when nothing else constrains it?",
         "options": ["u8", "i32", "i64", "usize"], "answer": 1, "explain": "Integer literals default to i32."},
        {"type": "output", "q": "What does this print?", "code": 'fn main() {\n    let x = 5;\n    let x = x * 2;\n    {\n        let x = x + 1;\n        print!("{x} ");\n    }\n    println!("{x}");\n}',
         "answer": "11 10", "explain": "The inner shadow (11) ends at the block; the outer x is 10."},
        {"type": "truefalse", "q": "Shadowing lets a name refer to a value of a different type.", "answer": True,
         "explain": "Each let creates a new variable, so the type may differ. A mut variable keeps its type."},
        {"type": "mcq", "q": "What is `200u8.checked_add(100)`?", "options": ["44", "255", "None", "a panic"], "answer": 2,
         "explain": "300 does not fit in u8, so checked_add returns None."},
        {"type": "fill", "q": "Constants must have an explicit ____ annotation, e.g. `const LIMIT: u32 = 10;`.", "answer": "type",
         "explain": "Unlike let, const never infers its type."},
        {"type": "debug", "q": "Why does this not compile?", "code": 'fn main() {\n    let items = [3, 4, 5];\n    let i: i32 = 1;\n    println!("{}", items[i]);\n}',
         "answer": "Array indexes must be usize; i is an i32.", "explain": "Declare `let i: usize = 1;` or convert with `items[i as usize]` after checking i is not negative."},
        {"type": "multi", "q": "Which statements about `char` are true?",
         "options": ["It is written with single quotes", "It always takes 1 byte", "It can hold any Unicode scalar value", "`'ab'` is a valid char"],
         "answer": [0, 2], "explain": "char is 4 bytes and holds exactly one Unicode scalar value."},
        {"type": "output", "q": "What does `println!(\"{}\", 300i32 as u8);` print?", "answer": "44",
         "explain": "as truncates to the low 8 bits: 300 - 256 = 44."},
        {"type": "short", "q": "Why should money not be stored as `f64`?",
         "answer": "Binary floating point cannot represent most decimal fractions exactly, so sums drift (0.1 + 0.2 != 0.3); store integer cents instead.",
         "explain": "Integer arithmetic on the smallest currency unit is exact."},
        {"type": "mcq", "q": "What happens when a debug build evaluates `let x: u8 = 255; let y = x + 1;` with x not known until run time?",
         "options": ["y is 0", "y is 256", "the program panics with an overflow error", "y is 255"], "answer": 2,
         "explain": "Debug builds check for overflow and panic; release builds wrap unless checks are enabled."},
    ],
}

L6 = {
    "title": "Assignment: Weather Station Summary",
    "minutes": 60,
    "body": r"""
## Learning objectives

- Combine arrays, tuples, numeric types and conversions in one program.
- Produce a clear, aligned report from raw data.
""",
    "assignment": {
        "title": "Weekly weather summary",
        "brief": "A weather station records, for each of seven days, the minimum and maximum temperature (tenths of a degree "
                 "as `i32`, to avoid floating point in storage) and the rainfall in millimetres (`u16`). Write a program that "
                 "prints a daily table and a weekly summary.",
        "requirements": [
            "Store the week as an array of seven tuples `(&str, i32, i32, u16)`: day name, min and max in tenths, rain.",
            "Print each day with min, max and daily range converted to degrees with one decimal.",
            "Compute the warmest day (highest max), the coldest night (lowest min), total rain and the number of dry days (0 mm).",
            "Compute the average of the daily maxima as `f64` with two decimals.",
            "Use no floating point until printing; no warnings.",
        ],
        "rubric": [("Data modelled with an array of tuples", 15), ("Correct daily table with conversions", 25),
                   ("Correct summary statistics", 30), ("Integer-only storage and explicit conversions", 15),
                   ("Clean, readable code", 15)],
        "hints": ["Convert tenths to degrees for printing with `f64::from(t) / 10.0`.",
                  "Track the warmest day by storing its index or its name together with the value."],
        "solution": ex("Weather station summary", r"""
fn deg(tenths: i32) -> f64 {
    f64::from(tenths) / 10.0
}

fn main() {
    let week: [(&str, i32, i32, u16); 7] = [
        ("Mon", 52, 141, 0),
        ("Tue", 61, 158, 3),
        ("Wed", 44, 120, 12),
        ("Thu", -8, 97, 0),
        ("Fri", 15, 133, 1),
        ("Sat", 70, 189, 0),
        ("Sun", 66, 175, 5),
    ];

    println!("{:<4}{:>7}{:>7}{:>7}{:>6}", "Day", "Min", "Max", "Range", "Rain");
    let mut warmest = week[0];
    let mut coldest = week[0];
    let mut rain_total: u32 = 0;
    let mut dry_days = 0;
    let mut max_sum = 0;
    for day in week {
        let (name, min, max, rain) = day;
        println!("{:<4}{:>7.1}{:>7.1}{:>7.1}{:>6}", name, deg(min), deg(max), deg(max - min), rain);
        if max > warmest.2 {
            warmest = day;
        }
        if min < coldest.1 {
            coldest = day;
        }
        rain_total += u32::from(rain);
        if rain == 0 {
            dry_days += 1;
        }
        max_sum += max;
    }
    println!();
    println!("Warmest day:  {} ({:.1})", warmest.0, deg(warmest.2));
    println!("Coldest night: {} ({:.1})", coldest.0, deg(coldest.1));
    println!("Total rain: {rain_total} mm, dry days: {dry_days}");
    println!("Average maximum: {:.2}", f64::from(max_sum) / 10.0 / week.len() as f64);
}
""", """
Day     Min    Max  Range  Rain
Mon     5.2   14.1    8.9     0
Tue     6.1   15.8    9.7     3
Wed     4.4   12.0    7.6    12
Thu    -0.8    9.7   10.5     0
Fri     1.5   13.3   11.8     1
Sat     7.0   18.9   11.9     0
Sun     6.6   17.5   10.9     5

Warmest day:  Sat (18.9)
Coldest night: Thu (-0.8)
Total rain: 21 mm, dry days: 3
Average maximum: 14.47
""", r"""
- Temperatures stay integers (tenths) for all comparisons and sums; `deg` converts only for printing.
- Tuples are `Copy` here (they contain only copyable values), so `warmest = day` simply copies the tuple.
- Sum of maxima = 1013 tenths = 101.3 degrees; divided by 7 = 14.47.
- Rain: 0 + 3 + 12 + 0 + 1 + 0 + 5 = 21 mm; three dry days.
"""),
    },
}

MODULE = {
    "title": "Variables, Mutability and Data Types",
    "description": "Bindings, mutability, constants and shadowing; integers, floats, booleans and characters; "
                   "overflow and conversions; tuples, arrays and type inference.",
    "sections": [
        {"title": "Concepts", "description": "Variables and Rust's scalar and compound types.", "lessons": [L1, L2, L3]},
        {"title": "Practice", "description": "Exercises on variables, types and conversions.", "lessons": [L4]},
        {"title": "Assessment", "description": "Quiz and assignment for Module 3.", "lessons": [L5, L6]},
    ],
}

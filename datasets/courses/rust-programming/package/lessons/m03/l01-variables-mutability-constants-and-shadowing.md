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

#### Example: Mutability, constants and shadowing

```rust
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
```

Expected output:

```text
Ada starts at level 1
Ada reached level 2
Ada reached level 3
Points after bonus: 150
In the block: inner
After the block: outer
```

- `const MAX_LEVEL: u32 = 3;` is a global constant with an explicit type.
- `let mut level = 1;` can be changed; `level += 1` adds one each time the `while` loop runs (Module 4).
- `points` is shadowed twice: first a string slice, then a parsed `u32`, then the value plus 30. `parse().unwrap()`
  converts text to a number and stops the program if the text is not a number (Module 10 handles this properly).
- The inner `message` exists only inside the braces; after the block the outer one is visible again.

#### Example: Assigning twice to an immutable variable

```rust
fn main() {
    let total = 10;
    println!("Total: {total}");
    total = 20;
    println!("Total: {total}");
}
```

Expected output:

```text
error[E0384]: cannot assign twice to immutable variable `total`
```

- `total` was declared without `mut`, so the assignment on line 4 is rejected at compile time.
- The compiler's help text suggests the fix: `let mut total = 10;`. If the new value is really a different
  quantity, shadowing (`let total = 20;`) or a new name is clearer.

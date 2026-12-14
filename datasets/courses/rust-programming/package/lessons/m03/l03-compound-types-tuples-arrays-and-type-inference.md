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

#### Example: Tuples and destructuring

```rust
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
```

Expected output:

```text
Grace is 42 years old
Grace earns 5150.75
min = -3, max = 12, range = 15
unit value: ()
```

- `employee.0` and `employee.1` read tuple fields by position.
- `let (name, _, salary) = employee;` destructures the tuple; `_` ignores the age.
- `min_max` returns two values as a tuple; the caller destructures them into `lo` and `hi`.
- `()` is the unit value; `{:?}` prints it as `()`.

#### Example: Arrays, safe access and iteration

```rust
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
```

Expected output:

```text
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
```

- `temps.iter().enumerate()` yields `(index, &value)` pairs; `total += t` works because adding a `&f64` to an `f64` is supported.
- The sum is 102.25; divided by 5 that is 20.45.
- `days.get(7)` returns `None` instead of panicking; `match` handles both cases (Module 8 covers `match`).
- `sort` needs a mutable array; `{:?}` prints the whole array.
- `contains` takes a reference to the value to look for, hence `&72`.

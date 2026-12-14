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

#### Example: Solution: seconds to days, hours, minutes and seconds

```rust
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
```

Expected output:

```text
98765 s = 1 d 03:26:05
```

- Constants can be built from other constants at compile time.
- 98,765 / 86,400 = 1 day; the remainder 12,365 s is 3 hours (10,800 s), leaving 1,565 s = 26 minutes and 5 seconds.
- `{hours:02}` pads to two digits.

#### Example: Solution: safe percentage and byte statistics

```rust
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
```

Expected output:

```text
85.0%
66.7%
0.0%
sum = 1166, average = 194.33, above 200 = 3
```

- `f64::from(u32)` is a lossless conversion; a total of zero returns 0.0 instead of dividing.
- Each `u8` is widened to `u32` before adding, so the sum 1166 cannot overflow.
- 255, 240 and 201 are above 200 (200 itself is not), so the count is 3. 1166 / 6 = 194.33.

#### Example: Solution: tax on integer cents

```rust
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
```

Expected output:

```text
subtotal 22.50 EUR
tax      1.80 EUR
total    24.30 EUR
```

- All amounts are whole cents, so additions are exact.
- 2250 x 8 = 18000; adding 50 before dividing by 100 rounds to the nearest cent: 180 cents.
- `/ 100` gives euros, `% 100` the cents, padded to two digits.

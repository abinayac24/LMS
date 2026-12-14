## Learning objectives

- Write small, pure functions and check them systematically.
- Organise a program the way a Cargo project with tests would be organised.

## Assignment: Unit converter with checks

Create a Cargo project `converter` with conversion functions for temperature, distance and weight. Write the functions as you would in a library, check each with assertions (in `#[cfg(test)]` tests in your project; the reference solution calls the same checks from `main` so it runs as one file), and print a conversion table.

### Requirements

1. Functions: `c_to_f`, `f_to_c`, `km_to_miles`, `miles_to_km`, `kg_to_lb`, `lb_to_kg`, all taking and returning `f64`.
2. Use the factors 1 mile = 1.609344 km and 1 kg = 2.20462262 lb.
3. At least two checks per function, including a round trip (`f_to_c(c_to_f(x))` gives back `x`) with a tolerance.
4. Print a table of 0, 10, 25 and 100 converted with each function, with two decimals, in aligned columns.
5. No compiler warnings; `cargo clippy` clean in your project.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct conversion functions | 30 |
| Meaningful checks including round trips and tolerance | 25 |
| Table output aligned and correctly rounded | 20 |
| Project structure (Cargo, tests module) and no warnings | 15 |
| Code clarity and naming | 10 |

### Hints

- Write a helper `fn close(a: f64, b: f64) -> bool { (a - b).abs() < 1e-9 }`.
- Loop over an array of inputs: `for x in [0.0, 10.0, 25.0, 100.0]`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Unit converter

```rust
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
```

Expected output:

```text
12 checks passed
     x     C->F     F->C   km->mi   mi->km   kg->lb   lb->kg
  0.00    32.00   -17.78     0.00     0.00     0.00     0.00
 10.00    50.00   -12.22     6.21    16.09    22.05     4.54
 25.00    77.00    -3.89    15.53    40.23    55.12    11.34
100.00   212.00    37.78    62.14   160.93   220.46    45.36
```

- `const` defines named constants; their type must be written out.
- Each conversion is a one-line function; Rust allows the whole body on one line.
- `run_checks` collects the boolean results in an array and asserts each one, naming the failing check.
- Values: f_to_c(10) = -22 x 5 / 9 = -12.22; km_to_miles(10) = 6.2137; lb_to_kg(25) = 11.3398; kg_to_lb(25) = 55.1156.
- In your Cargo project, move each check into a `#[test]` function inside `#[cfg(test)] mod tests`.

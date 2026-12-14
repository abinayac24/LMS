## Learning objectives

By the end of this lesson you will be able to:

- add, update and remove dependencies with `cargo add` or by editing `Cargo.toml`,
- read version requirements such as `"1.0"`, `"^1.2.3"`, `"~1.2"` and `"=1.2.3"`,
- find crates and their documentation on crates.io and docs.rs,
- turn on optional crate features and use development-only dependencies.

## Crates.io and docs.rs

The Rust community publishes open-source libraries ("crates") on **crates.io**. Every published crate's API
documentation is built automatically on **docs.rs**. Before adding a crate, look at its download count, the date of
the last release, its licence and whether its documentation is complete.

## Adding a dependency

Either run

```text
cargo add rand
```

or edit `Cargo.toml` yourself:

```toml
[dependencies]
rand = "0.8"
serde = { version = "1.0", features = ["derive"] }
```

The next `cargo build` downloads the crate and its own dependencies, compiles them once and caches the result.
`cargo remove rand` takes it out again.

## Version requirements

Cargo uses **semantic versioning**: a new MAJOR version may break your code, MINOR adds features compatibly, PATCH
fixes bugs. For versions starting with `0.`, the minor number acts as the breaking one.

| Requirement | Accepts | Notes |
|---|---|---|
| `"1.2.3"` (same as `"^1.2.3"`) | `>=1.2.3, <2.0.0` | the default: any compatible version |
| `"0.8"` | `>=0.8.0, <0.9.0` | for 0.x, the minor version is the breaking one |
| `"~1.2"` | `>=1.2.0, <1.3.0` | only patch updates |
| `"=1.2.3"` | exactly 1.2.3 | rarely needed |
| `"*"` | anything | not allowed on crates.io; avoid |

`Cargo.lock` pins the exact version chosen. `cargo update` moves to the newest versions that still satisfy the
requirements; `cargo tree` shows the whole dependency tree.

## Features and dev-dependencies

Crates can have optional **features**, switched on per project (`features = ["derive"]` above). Dependencies needed
only for tests and examples go in their own section, so they are not compiled into your program:

```toml
[dev-dependencies]
pretty_assertions = "1"
```

## An example that uses a crate

The example below uses the `rand` crate. It cannot be run as a single file with `rustc`, because `rustc` does not
download crates. Create it with Cargo instead:

```text
cargo new dice
cd dice
cargo add rand@0.8
(paste the code into src/main.rs)
cargo run
```

Its output changes on every run, because the numbers are random.

## Why the standard library is not everything

Rust keeps its standard library small and stable on purpose: random numbers, regular expressions, HTTP, JSON and
date handling live in crates (`rand`, `regex`, `reqwest`, `serde_json`, `chrono`). The second example shows what you
would have to write yourself without `rand`: a tiny *linear congruential generator*. It is deterministic (the same
seed always gives the same numbers) and is fine for a simulation exercise, but it is **not** suitable for security.

## Common mistakes

- **Using `"*"` or very old versions.** Pin a sensible requirement such as `"1"` or `"0.8"`.
- **Forgetting the feature.** `#[derive(Serialize)]` fails with "cannot find derive macro" when `serde` was added
  without `features = ["derive"]`.
- **Copying code for a different major version.** Crate APIs change between majors (for example `rand` 0.8 and 0.9).
  Check the version on docs.rs matches the one in your `Cargo.toml`.
- **Too many dependencies.** Each crate adds compile time and supply-chain risk. Prefer the standard library when
  it is enough.

#### Example: Rolling dice with the rand crate

```rust
use rand::Rng;

fn main() {
    let mut rng = rand::thread_rng();
    for roll in 1..=3 {
        let value: u8 = rng.gen_range(1..=6);
        println!("Roll {roll}: {value}");
    }
}
```

- `use rand::Rng;` brings the `Rng` trait into scope; its methods such as `gen_range` become available.
- `rand::thread_rng()` returns a generator seeded by the operating system.
- `gen_range(1..=6)` returns a number from 1 to 6 inclusive. The output differs on every run.

#### Example: A deterministic pseudo-random generator with the standard library

```rust
struct Lcg {
    state: u64,
}

impl Lcg {
    fn new(seed: u64) -> Lcg {
        Lcg { state: seed }
    }

    fn next(&mut self) -> u64 {
        self.state = self.state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        self.state >> 33
    }

    fn roll(&mut self) -> u64 {
        self.next() % 6 + 1
    }
}

fn main() {
    let mut a = Lcg::new(42);
    let mut b = Lcg::new(42);
    let first: Vec<u64> = (0..5).map(|_| a.roll()).collect();
    let second: Vec<u64> = (0..5).map(|_| b.roll()).collect();
    println!("Same seed gives the same rolls: {}", first == second);
    println!("All rolls between 1 and 6: {}", first.iter().all(|r| (1..=6).contains(r)));
}
```

Expected output:

```text
Same seed gives the same rolls: true
All rolls between 1 and 6: true
```

- `struct Lcg` stores the generator state; `impl Lcg` gives it methods (Module 7 explains both).
- `wrapping_mul` and `wrapping_add` deliberately wrap around on overflow instead of panicking, which is what this
  algorithm needs. The constants are the well-known 64-bit multiplier and increment of the PCG family.
- `self.state >> 33` keeps the higher, better-mixed bits.
- Two generators with the same seed produce identical sequences, which the program confirms instead of printing
  the numbers themselves.

## Learning objectives

- Check your understanding of Cargo commands, manifests, dependencies and tests.

## Questions

**Q1.** *(Multiple choice (one answer))* Which command type-checks a project fastest without producing an executable?

- A. cargo build
- B. cargo run
- C. cargo check
- D. cargo test

**Q2.** *(Fill in the blank)* Arguments for your program come after ____ in `cargo run ____ input.txt`.

**Q3.** *(Multiple choice (one answer))* Which versions does the requirement `rand = "0.8"` accept?

- A. >=0.8.0 and <1.0.0
- B. >=0.8.0 and <0.9.0
- C. exactly 0.8.0
- D. any version

**Q4.** *(True or false)* Cargo.lock records the exact versions of all dependencies used in a build.

- True
- False

**Q5.** *(Multiple choice (several answers))* Which statements about `#[cfg(test)] mod tests` are true?

- A. It is compiled only when running tests
- B. Its functions run every time main runs
- C. `use super::*;` gives it access to the parent module's items
- D. Each test function needs #[test]

**Q6.** *(Find the bug)* `cargo build` rejects this manifest. Why?

```toml
[package]
name = "tool"
version = "1"
edition = "2021"
```

**Q7.** *(Short answer)* Why should you never measure program speed with a debug build?

**Q8.** *(Predict the output)* What does `assert_eq!(2 + 2, 4); println!("ok");` print when run in main?

**Q9.** *(Multiple choice (one answer))* Where does `cargo build --release` put the executable?

- A. target/debug/
- B. target/release/
- C. bin/
- D. src/release/

**Q10.** *(True or false)* Code examples inside `///` documentation comments can be compiled and run by `cargo test`.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C (cargo check)  
cargo check skips code generation, so it is the quickest way to see compiler errors.

**Q2.** --  
Everything after `--` goes to the program; options before it are Cargo's.

**Q3.** B (>=0.8.0 and <0.9.0)  
For 0.x crates the minor version is treated as breaking, so caret 0.8 means <0.9.0.

**Q4.** True  
That is its purpose; commit it for applications to get reproducible builds.

**Q5.** A (It is compiled only when running tests), C (`use super::*;` gives it access to the parent module's items), D (Each test function needs #[test])  
The test module is excluded from normal builds; tests never run from main.

**Q6.** The package version must have three parts, e.g. "1.0.0".  
Only dependency requirements may be abbreviated; the package's own version is a full semantic version.

**Q7.** Debug builds are unoptimised and include extra checks (such as overflow checks), so they can be many times slower than release builds.  
Use cargo run --release or cargo build --release for timing.

**Q8.** ok  
The assertion holds, so execution continues and prints ok. A failed assertion would panic first.

**Q9.** B (target/release/)  
Release artifacts go to target/release, debug ones to target/debug.

**Q10.** True  
They are doc tests, which keep documentation examples correct.

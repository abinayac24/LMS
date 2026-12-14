## Learning objectives

- Check your understanding of the Rust tool chain, the structure of a program and formatted output.

Answer every question before opening the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which tool installs and updates the Rust compiler and its components?

- A. cargo
- B. rustup
- C. rustc
- D. rust-analyzer

**Q2.** *(True or false)* Rust uses a garbage collector to free memory that is no longer used.

- True
- False

**Q3.** *(Predict the output)* What does this program print?

```rust
fn main() {
    println!("[{:>5}]", 42);
}
```

**Q4.** *(Fill in the blank)* `println` ends with `!` because it is a ____, not a function.

**Q5.** *(Multiple choice (several answers))* Which of these commands are part of a normal Rust installation made with rustup? (choose all that apply)

- A. rustc --version
- B. cargo new demo
- C. npm install rust
- D. rustup update

**Q6.** *(Find the bug)* Why does this program fail to compile?

```rust
fn main() {
    let total = 10;
    println!("Total: {} {}", total);
}
```

**Q7.** *(Multiple choice (one answer))* What is the purpose of `--edition 2021` in `rustc --edition 2021 main.rs`?

- A. It selects the compiler version to download
- B. It selects the language edition rules used to compile the file
- C. It turns on optimisations
- D. It produces a 2021-compatible Windows executable

**Q8.** *(Predict the output)* What does this print?

```rust
fn main() {
    println!("{:.1}|{:03}|{{x}}", 2.26, 7);
}
```

**Q9.** *(Short answer)* Name the editor extension recommended for Rust in VS Code and two things it provides.

**Q10.** *(True or false)* On Windows, Rust needs the Microsoft C++ build tools (or another linker) to produce executables.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** B (rustup)  
rustup manages tool chains. rustc is the compiler, cargo the build tool, rust-analyzer the editor language server.

**Q2.** False  
Rust has no garbage collector. Memory is freed deterministically when its owner goes out of scope (Module 5).

**Q3.** [   42]  
`{:>5}` right-aligns the value in five characters: three spaces and then 42.

**Q4.** macro  
Macros are expanded at compile time; that lets println! accept any number of arguments and check them.

**Q5.** A (rustc --version), B (cargo new demo), D (rustup update)  
rustc, cargo and rustup are installed by rustup. npm is the Node.js package manager and has nothing to do with Rust.

**Q6.** The format string has two placeholders but only one argument is supplied.  
println! checks placeholders against arguments at compile time. Remove one `{}` or add a second argument.

**Q7.** B (It selects the language edition rules used to compile the file)  
Editions select language rules. rustc defaults to the 2015 edition; Cargo projects set the edition in Cargo.toml.

**Q8.** 2.3|007|{x}  
`{:.1}` rounds 2.26 to one decimal: 2.3; `{:03}` pads 7 to 007; `{{x}}` prints the literal text {x}.

**Q9.** rust-analyzer: for example code completion, inline type hints, error underlines, go to definition, Run/Debug links.  
rust-analyzer is the official language server; it works best when you open the folder containing Cargo.toml.

**Q10.** True  
The default Windows target uses the MSVC linker; rustup-init offers to install the build tools.

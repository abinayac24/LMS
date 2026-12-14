## Learning objectives

By the end of this lesson you will be able to:

- install the Rust tool chain with rustup on Windows, macOS or Linux,
- explain what rustup, rustc and cargo each do,
- keep the tool chain up to date and add components such as `rustfmt` and `clippy`,
- set up Visual Studio Code with the rust-analyzer extension.

## The pieces of the tool chain

| Tool | What it does |
|---|---|
| `rustup` | installs and updates Rust tool chains (stable, beta, nightly) and their components |
| `rustc` | the compiler: turns a `.rs` file into an executable |
| `cargo` | the build tool and package manager: creates projects, downloads dependencies, builds, runs and tests |
| `rustfmt` | formats source code in the standard style (`cargo fmt`) |
| `clippy` | a linter with hundreds of checks for common mistakes (`cargo clippy`) |
| `rust-analyzer` | the language server your editor uses for completion, inline errors and refactoring |

Always install Rust through **rustup**, the official installer linked from <https://www.rust-lang.org/tools/install>.
Packages from Linux distributions or other package managers are often several versions old.

## Windows

1. Rust on Windows uses Microsoft's linker. If you do not have it, the installer offers to install the
   **Visual Studio C++ Build Tools** (the "Desktop development with C++" workload). Accept: without them `rustc`
   cannot produce executables and you will see an error about `link.exe`.
2. Download and run `rustup-init.exe` from the official install page. Choose the default installation (option 1).
3. Close and reopen your terminal so that the new `PATH` (which includes `%USERPROFILE%\.cargo\bin`) is loaded.

## macOS

1. Install Apple's command-line tools (they provide the linker): `xcode-select --install`.
2. In Terminal run the command shown on the install page:

```text
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

3. Choose the default installation, then either open a new terminal or run `source "$HOME/.cargo/env"`.

## Linux

1. Make sure a C linker is installed (`build-essential` on Debian/Ubuntu, `gcc` on Fedora).
2. Run the same `curl ... | sh` command as on macOS and choose the default installation.
3. Open a new terminal or run `source "$HOME/.cargo/env"`.

## Checking the installation

```text
rustc --version
cargo --version
rustup --version
```

Each command prints a version number, for example `rustc 1.NN.0 (...)`. If you see "command not found", the
terminal has not picked up the new `PATH`: open a new terminal window.

## Keeping Rust up to date

| Command | Effect |
|---|---|
| `rustup update` | installs the newest stable compiler (released every six weeks) |
| `rustup component add rustfmt clippy` | adds the formatter and linter (usually installed by default) |
| `rustup doc` | opens the complete offline documentation, including the Rust book, in your browser |
| `rustup self uninstall` | removes everything rustup installed |
| `rustup toolchain list` | shows the installed tool chains |

## Visual Studio Code and rust-analyzer

1. Install Visual Studio Code from its official website.
2. Open the Extensions view (Ctrl+Shift+X, or Cmd+Shift+X on macOS) and install **rust-analyzer** (publisher:
   *The Rust Programming Language*). Do not install the old, deprecated "Rust" extension at the same time.
3. Open a folder that contains a Cargo project (a `Cargo.toml` file). rust-analyzer indexes it and then shows types
   next to variables, red underlines for errors, and "Run | Debug" links above `fn main`.
4. Optional: enable "Format on Save" in settings so rustfmt formats your file whenever you save.

For step-through debugging install the **CodeLLDB** extension (macOS/Linux) or use the Microsoft **C/C++**
extension on Windows; both are optional for this course.

## A program to test your set-up

The example below uses only the standard library. It prints facts that the compiler knows about the machine it
compiled for, which confirms that compiling and running both work.

## Common mistakes

- **Missing linker.** Errors such as `linker 'cc' not found` (macOS/Linux) or `link.exe not found` (Windows) mean
  step 1 of your platform was skipped. Install the build tools and try again; Rust itself does not need reinstalling.
- **Old terminal window.** The installer changes `PATH`, but already-open terminals keep the old value.
- **Two Rust installations.** A distribution package and rustup can fight over which `rustc` runs. Remove the
  distribution package and keep rustup.
- **Running VS Code on a single file.** rust-analyzer works best when you open the *folder* that contains
  `Cargo.toml`. On a lone `.rs` file it shows only limited help.

#### Example: Checking that the tool chain works

```rust
fn main() {
    let pointer_bits = std::mem::size_of::<usize>() * 8;
    println!("Rust is installed and working.");
    println!("usize is {} bits wide on this target.", pointer_bits);
    println!("An i32 takes {} bytes.", std::mem::size_of::<i32>());
    println!("A char takes {} bytes.", std::mem::size_of::<char>());
}
```

Expected output:

```text
Rust is installed and working.
usize is 64 bits wide on this target.
An i32 takes 4 bytes.
A char takes 4 bytes.
```

- `std::mem::size_of::<usize>()` returns the size of the type `usize` in bytes. The `::<usize>` part (called the
  *turbofish*) tells a generic function which type to use.
- On a 64-bit computer `usize` is 8 bytes, so the program prints 64. On a 32-bit target it would print 32.
- An `i32` is always 4 bytes. A `char` is also 4 bytes because Rust's `char` holds any Unicode scalar value, not just ASCII.

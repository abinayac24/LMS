"""Small helpers and the verified link list for RUST-101 (every URL was checked with curl: HTTP 200;
every video was confirmed through YouTube oEmbed: title and channel are copied from it)."""

BOOK = "https://doc.rust-lang.org/book/"
STD = "https://doc.rust-lang.org/std/"


def ex(name, source, output=None, explain="", **kw):
    """One CODE entry. `source`/`output` are stripped of surrounding blank lines by course_gen."""
    d = {"name": name, "source": source, "explain": explain}
    if output is not None:
        d["output"] = output
    d.update(kw)
    return d


def fail(name, source, error_line, explain=""):
    """An example that must NOT compile; the expected output is the key rustc error line."""
    return {"name": name, "source": source, "output": error_line, "check": "lines",
            "expect_fail": True, "explain": explain}


L = {
    "install": ("https://www.rust-lang.org/tools/install", "Install Rust (rust-lang.org)"),
    "learn": ("https://www.rust-lang.org/learn", "Learn Rust (rust-lang.org)"),
    "rustup": ("https://rustup.rs/", "rustup: the Rust toolchain installer (rustup.rs)"),
    "book": (BOOK, "The Rust Programming Language book (doc.rust-lang.org)"),
    "b_install": (BOOK + "ch01-01-installation.html", "The Rust Book: Installation"),
    "b_hello": (BOOK + "ch01-02-hello-world.html", "The Rust Book: Hello, World!"),
    "b_cargo": (BOOK + "ch01-03-hello-cargo.html", "The Rust Book: Hello, Cargo!"),
    "b_guess": (BOOK + "ch02-00-guessing-game-tutorial.html", "The Rust Book: Programming a Guessing Game"),
    "b_vars": (BOOK + "ch03-01-variables-and-mutability.html", "The Rust Book: Variables and Mutability"),
    "b_types": (BOOK + "ch03-02-data-types.html", "The Rust Book: Data Types"),
    "b_fns": (BOOK + "ch03-03-how-functions-work.html", "The Rust Book: Functions"),
    "b_flow": (BOOK + "ch03-05-control-flow.html", "The Rust Book: Control Flow"),
    "b_own": (BOOK + "ch04-01-what-is-ownership.html", "The Rust Book: What Is Ownership?"),
    "b_refs": (BOOK + "ch04-02-references-and-borrowing.html", "The Rust Book: References and Borrowing"),
    "b_slices": (BOOK + "ch04-03-slices.html", "The Rust Book: The Slice Type"),
    "b_structs": (BOOK + "ch05-01-defining-structs.html", "The Rust Book: Defining and Instantiating Structs"),
    "b_structex": (BOOK + "ch05-02-example-structs.html", "The Rust Book: An Example Program Using Structs"),
    "b_methods": (BOOK + "ch05-03-method-syntax.html", "The Rust Book: Method Syntax"),
    "b_enums": (BOOK + "ch06-01-defining-an-enum.html", "The Rust Book: Defining an Enum"),
    "b_match": (BOOK + "ch06-02-match.html", "The Rust Book: The match Control Flow Construct"),
    "b_iflet": (BOOK + "ch06-03-if-let.html", "The Rust Book: Concise Control Flow with if let"),
    "b_patterns": (BOOK + "ch19-00-patterns.html", "The Rust Book: Patterns and Matching"),
    "b_patsyntax": (BOOK + "ch19-03-pattern-syntax.html", "The Rust Book: Pattern Syntax"),
    "b_packages": (BOOK + "ch07-00-managing-growing-projects-with-packages-crates-and-modules.html",
                   "The Rust Book: Packages, Crates, and Modules"),
    "b_modules": (BOOK + "ch07-02-defining-modules-to-control-scope-and-privacy.html",
                  "The Rust Book: Defining Modules to Control Scope and Privacy"),
    "b_use": (BOOK + "ch07-04-bringing-paths-into-scope-with-the-use-keyword.html",
              "The Rust Book: Bringing Paths into Scope with use"),
    "b_files": (BOOK + "ch07-05-separating-modules-into-different-files.html",
                "The Rust Book: Separating Modules into Different Files"),
    "b_vec": (BOOK + "ch08-01-vectors.html", "The Rust Book: Storing Lists of Values with Vectors"),
    "b_strings": (BOOK + "ch08-02-strings.html", "The Rust Book: Storing UTF-8 Encoded Text with Strings"),
    "b_hashmap": (BOOK + "ch08-03-hash-maps.html", "The Rust Book: Storing Keys with Associated Values in Hash Maps"),
    "b_errors": (BOOK + "ch09-00-error-handling.html", "The Rust Book: Error Handling"),
    "b_result": (BOOK + "ch09-02-recoverable-errors-with-result.html", "The Rust Book: Recoverable Errors with Result"),
    "b_panic": (BOOK + "ch09-03-to-panic-or-not-to-panic.html", "The Rust Book: To panic! or Not to panic!"),
    "b_generics": (BOOK + "ch10-01-syntax.html", "The Rust Book: Generic Data Types"),
    "b_traits": (BOOK + "ch10-02-traits.html", "The Rust Book: Traits: Defining Shared Behavior"),
    "b_lifetimes": (BOOK + "ch10-03-lifetime-syntax.html", "The Rust Book: Validating References with Lifetimes"),
    "b_tests": (BOOK + "ch11-01-writing-tests.html", "The Rust Book: How to Write Tests"),
    "b_testorg": (BOOK + "ch11-03-test-organization.html", "The Rust Book: Test Organization"),
    "b_io": (BOOK + "ch12-00-an-io-project.html", "The Rust Book: An I/O Project: Building a Command Line Program"),
    "b_modularity": (BOOK + "ch12-03-improving-error-handling-and-modularity.html",
                     "The Rust Book: Refactoring to Improve Modularity and Error Handling"),
    "b_closures": (BOOK + "ch13-01-closures.html", "The Rust Book: Closures"),
    "b_iterators": (BOOK + "ch13-02-iterators.html", "The Rust Book: Processing a Series of Items with Iterators"),
    "b_workspaces": (BOOK + "ch14-03-cargo-workspaces.html", "The Rust Book: Cargo Workspaces"),
    "b_box": (BOOK + "ch15-01-box.html", "The Rust Book: Using Box<T> to Point to Data on the Heap"),
    "b_rc": (BOOK + "ch15-04-rc.html", "The Rust Book: Rc<T>, the Reference Counted Smart Pointer"),
    "b_refcell": (BOOK + "ch15-05-interior-mutability.html", "The Rust Book: RefCell<T> and the Interior Mutability Pattern"),
    "b_threads": (BOOK + "ch16-01-threads.html", "The Rust Book: Using Threads to Run Code Simultaneously"),
    "b_channels": (BOOK + "ch16-02-message-passing.html", "The Rust Book: Using Message Passing to Transfer Data Between Threads"),
    "b_shared": (BOOK + "ch16-03-shared-state.html", "The Rust Book: Shared-State Concurrency"),
    "b_traitobj": (BOOK + "ch18-02-trait-objects.html", "The Rust Book: Using Trait Objects to Abstract over Shared Behavior"),
    "std": (STD, "The Rust Standard Library documentation"),
    "s_vec": (STD + "vec/struct.Vec.html", "std::vec::Vec (Rust standard library)"),
    "s_hashmap": (STD + "collections/struct.HashMap.html", "std::collections::HashMap (Rust standard library)"),
    "s_btreemap": (STD + "collections/struct.BTreeMap.html", "std::collections::BTreeMap (Rust standard library)"),
    "s_collections": (STD + "collections/index.html", "std::collections module (Rust standard library)"),
    "s_string": (STD + "string/struct.String.html", "std::string::String (Rust standard library)"),
    "s_str": (STD + "primitive.str.html", "Primitive type str (Rust standard library)"),
    "s_slice": (STD + "primitive.slice.html", "Primitive type slice (Rust standard library)"),
    "s_option": (STD + "option/enum.Option.html", "std::option::Option (Rust standard library)"),
    "s_result": (STD + "result/enum.Result.html", "std::result::Result (Rust standard library)"),
    "s_error": (STD + "error/trait.Error.html", "std::error::Error trait (Rust standard library)"),
    "s_from": (STD + "convert/trait.From.html", "std::convert::From trait (Rust standard library)"),
    "s_iter": (STD + "iter/trait.Iterator.html", "std::iter::Iterator trait (Rust standard library)"),
    "s_box": (STD + "boxed/struct.Box.html", "std::boxed::Box (Rust standard library)"),
    "s_rc": (STD + "rc/struct.Rc.html", "std::rc::Rc (Rust standard library)"),
    "s_refcell": (STD + "cell/struct.RefCell.html", "std::cell::RefCell (Rust standard library)"),
    "s_arc": (STD + "sync/struct.Arc.html", "std::sync::Arc (Rust standard library)"),
    "s_mutex": (STD + "sync/struct.Mutex.html", "std::sync::Mutex (Rust standard library)"),
    "s_mpsc": (STD + "sync/mpsc/index.html", "std::sync::mpsc channels (Rust standard library)"),
    "s_thread": (STD + "thread/index.html", "std::thread module (Rust standard library)"),
    "s_fmt": (STD + "fmt/index.html", "std::fmt formatting (Rust standard library)"),
    "s_ops": (STD + "ops/index.html", "std::ops operator traits (Rust standard library)"),
    "s_args": (STD + "env/fn.args.html", "std::env::args (Rust standard library)"),
    "s_io": (STD + "io/index.html", "std::io module (Rust standard library)"),
    "s_exit": (STD + "process/fn.exit.html", "std::process::exit (Rust standard library)"),
    "s_assert_eq": (STD + "macro.assert_eq.html", "assert_eq! macro (Rust standard library)"),
    "cargo": ("https://doc.rust-lang.org/cargo/", "The Cargo Book"),
    "c_first": ("https://doc.rust-lang.org/cargo/getting-started/first-steps.html", "The Cargo Book: First Steps with Cargo"),
    "c_deps": ("https://doc.rust-lang.org/cargo/guide/dependencies.html", "The Cargo Book: Dependencies"),
    "c_tests": ("https://doc.rust-lang.org/cargo/guide/tests.html", "The Cargo Book: Tests"),
    "c_manifest": ("https://doc.rust-lang.org/cargo/reference/manifest.html", "The Cargo Book: The Manifest Format"),
    "rbe": ("https://doc.rust-lang.org/rust-by-example/", "Rust by Example (doc.rust-lang.org)"),
    "reference": ("https://doc.rust-lang.org/reference/", "The Rust Reference"),
    "e0382": ("https://doc.rust-lang.org/error_codes/E0382.html", "Rust compiler error index: E0382"),
    "e0502": ("https://doc.rust-lang.org/error_codes/E0502.html", "Rust compiler error index: E0502"),
    "e0106": ("https://doc.rust-lang.org/error_codes/E0106.html", "Rust compiler error index: E0106"),
    "errindex": ("https://doc.rust-lang.org/error_codes/error-index.html", "Rust compiler error index"),
    "rustc": ("https://doc.rust-lang.org/rustc/what-is-rustc.html", "The rustc book: What is rustc?"),
    "ra": ("https://rust-analyzer.github.io/", "rust-analyzer (official site)"),
    "vscode": ("https://code.visualstudio.com/docs/languages/rust", "Rust in Visual Studio Code (code.visualstudio.com)"),
    "clippy": ("https://doc.rust-lang.org/clippy/", "Clippy documentation (doc.rust-lang.org)"),
    "rustfmt": ("https://rust-lang.github.io/rustfmt/", "rustfmt configuration options (rust-lang.github.io)"),
    "apiguide": ("https://rust-lang.github.io/api-guidelines/", "Rust API Guidelines (rust-lang.github.io)"),
    "rustdoc": ("https://doc.rust-lang.org/rustdoc/", "The rustdoc book"),
    "edition": ("https://doc.rust-lang.org/edition-guide/", "The Rust Edition Guide"),
    "docsrs": ("https://docs.rs/", "docs.rs: documentation for crates"),
    # videos (YouTube oEmbed confirmed)
    "v_fcc_complete": ("https://www.youtube.com/watch?v=BpPEoZW5IiY",
                       "Video: Learn Rust Programming - Complete Course (freeCodeCamp.org)"),
    "v_fcc_beginners": ("https://www.youtube.com/watch?v=MsocPEZBd-M",
                        "Video: Rust Programming Course for Beginners - Tutorial (freeCodeCamp.org)"),
    "v_traversy": ("https://www.youtube.com/watch?v=zF34dRivLOw", "Video: Rust Crash Course | Rustlang (Traversy Media)"),
    "v_ownership": ("https://www.youtube.com/watch?v=VFIOSWy93H0", "Video: Understanding Ownership in Rust (Let's Get Rusty)"),
    "v_lifetimes": ("https://www.youtube.com/watch?v=MSi3E5Z8oRw", "Video: Understanding Rust Lifetimes (Ryan Levick)"),
    "v_threads": ("https://www.youtube.com/watch?v=06WcsNPUNC8", "Video: Concurrency in Rust - Creating Threads (Let's Get Rusty)"),
}


def links(*keys):
    return [L[k] for k in keys]

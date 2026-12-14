from h import L, C, Q, A, M
from links import links

exceptions = L("Exceptions and Error Handling Strategies", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- throw and catch standard and custom exceptions derived from `std::exception`,
- catch exceptions by `const&` in most-specific-to-most-general order,
- explain `noexcept`, stack unwinding, and exception-safety guarantees (basic, strong, nothrow),
- decide when to use exceptions vs return values (`std::optional` / error codes) vs assertions.

## Standard exception handling

Use exceptions for **exceptional runtime failures** that a function cannot handle locally (missing files, invalid parsed configuration, violated API preconditions). Always throw by value (`throw std::invalid_argument("...");`) and catch by **`const&`** (`catch (const std::exception& e)`) so you avoid object slicing and unnecessary copies.

```
std::exception
 ├── std::logic_error       (invalid_argument, out_of_range, length_error)
 └── std::runtime_error     (overflow_error, underflow_error, system_error)
```

## Stack unwinding and noexcept

When an exception is thrown, C++ destroys all local stack objects in reverse order as it unwinds the call stack back to the matching `catch` block. Because destructors run during unwinding, **never let a destructor throw an exception** (destructors are implicitly `noexcept`!). Mark functions that cannot fail (like swap, move constructors, simple getters) as `noexcept` so the compiler and containers like `std::vector` can optimize moves safely.

## Real-world application and common mistakes

Server request handlers, database drivers, and parsers throw typed exceptions at low levels and convert them into structured error responses at a top-level boundary.

- Catching by value (`catch (std::exception e)`), which slices derived messages off!
- Using `catch (...)` everywhere to silently swallow errors without logging or recovering.
- Using exceptions for ordinary control flow (like ending a loop).
- Letting an exception escape a destructor during stack unwinding, which immediately terminates the process (`std::terminate`).
- Returning raw error codes silently where callers easily ignore them instead of either throwing or marking return values `[[nodiscard]]`.
""", code=[
    C("Custom exception class and stack unwinding", r"""
#include <iostream>
#include <stdexcept>
#include <string>

class ValidationError : public std::runtime_error {
public:
    ValidationError(int line, const std::string& msg)
        : std::runtime_error("line " + std::to_string(line) + ": " + msg), line_(line) {}
    int line() const noexcept { return line_; }
private:
    int line_;
};

struct ScopeTrace {
    std::string name;
    explicit ScopeTrace(std::string n) : name(std::move(n)) {
        std::cout << "enter " << name << '\n';
    }
    ~ScopeTrace() { std::cout << "exit " << name << '\n'; }
};

int parse_port(const std::string& s, int line) {
    ScopeTrace trace("parse_port");
    std::size_t pos = 0;
    int port = std::stoi(s, &pos);
    if (pos != s.size()) throw ValidationError(line, "trailing characters");
    if (port < 1 || port > 65535) throw ValidationError(line, "port out of range 1..65535");
    return port;
}

int main() {
    for (const char* raw : {"8080", "99999", "80abc"}) {
        try {
            int p = parse_port(raw, 12);
            std::cout << "valid port: " << p << '\n';
        } catch (const ValidationError& e) {
            std::cout << "ValidationError (line " << e.line() << "): " << e.what() << '\n';
        } catch (const std::exception& e) {
            std::cout << "Error: " << e.what() << '\n';
        }
    }
}
""", r"""
enter parse_port
exit parse_port
valid port: 8080
enter parse_port
exit parse_port
ValidationError (line 12): line 12: port out of range 1..65535
enter parse_port
exit parse_port
ValidationError (line 12): line 12: trailing characters
""", "When `parse_port` throws `ValidationError`, `ScopeTrace`'s destructor still runs during stack unwinding, preventing resource leaks."),
], links=links("exceptions", "exception"))

debugging = L("Assertions, Compiler Warnings and Debugging Tools", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- distinguish compile-time `static_assert` from runtime `assert` and exception checks,
- compile with strict warnings (`-Wall -Wextra -Wconversion`) and sanitizers (`-fsanitize=address,undefined`),
- apply a systematic debugging workflow using GDB/IDE breakpoints and minimal reproductions.

## Three lines of defence against bugs

1. **Compile-time (`static_assert`)**: verifies type sizes, template invariants, and constant expressions at compile time with zero runtime cost (`static_assert(sizeof(int) >= 4);`).
2. **Debug-time (`assert` from `<cassert>`)**: checks internal programmer invariants that should *never* happen unless code has a bug. Compiled out when `NDEBUG` is defined in release builds, so never put side effects inside `assert(...)`!
3. **Runtime validation (exceptions / `std::optional`)**: checks external untrusted input (user input, files, network) in both debug and release builds.

## Sanitizers and GDB

During development with GCC or Clang, compiling with `-g -fsanitize=address,undefined` catches out-of-bounds reads, use-after-free, memory leaks, and signed integer overflow immediately with exact line numbers. When logic bugs remain, launch `gdb ./app`, set a breakpoint (`break parse_port`), inspect locals (`print port`), and view the call stack (`backtrace`).

## Real-world application and common mistakes

Production C++ teams run AddressSanitizer (ASan) and UndefinedBehaviorSanitizer (UBSan) on every pull request in CI so memory errors fail builds immediately rather than turning into intermittent production crashes. Never write `assert(file.open(...))` — in a release build with `-DNDEBUG`, the entire expression inside `assert(...)` disappears and the file never opens! Likewise, never ignore compiler warnings about signed/unsigned comparisons or uninitialized variables; treat `-Wall -Wextra` as mandatory hygiene.
""", code=[
    C("static_assert, runtime validation and strong exception guarantee", r"""
#include <cassert>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

static_assert(sizeof(std::int64_t) == 8, "int64_t must be 64 bits");

// Strong exception guarantee: either all items are added or vector is unchanged
void append_positive(std::vector<int>& target, const std::vector<int>& batch) {
    std::vector<int> staging = target;
    for (int x : batch) {
        if (x <= 0) throw std::invalid_argument("batch contains non-positive value");
        staging.push_back(x);
    }
    target.swap(staging); // swap is noexcept!
}

int main() {
    std::vector<int> nums{10, 20};
    try {
        append_positive(nums, {30, -5});
    } catch (const std::exception& e) {
        std::cout << "Caught: " << e.what() << '\n';
    }
    assert(nums.size() == 2);
    std::cout << "nums unchanged, size=" << nums.size() << ": " << nums[0] << ' ' << nums[1] << '\n';
}
""", r"""
Caught: batch contains non-positive value
nums unchanged, size=2: 10 20
""", "Modifying a `staging` copy and calling `noexcept` `target.swap(staging)` at the end gives the strong exception guarantee: `nums` stays `{10, 20}` when `-5` triggers an exception."),
], links=links("assert", "gdb"))

practice = L("Practice: Error Handling and Debugging", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- design exception-safe functions using copy-and-swap and RAII,
- choose appropriately between `static_assert`, `assert`, and exceptions,
- diagnose silent bugs caused by catching by value or placing side effects inside `assert`.

## Beginner

**B1. Safe integer division.** Write `int safe_div(int a, int b)` throwing `std::invalid_argument` if `b == 0` and test both valid and error paths.

## Intermediate

**I1. Config port/timeout parser.** Parse `"port=8080;timeout=30"` into a struct, throwing `std::runtime_error` on missing `=` or non-positive numbers.

**I2. Exception hierarchy.** Define `AppError : std::runtime_error` with subclasses `ConfigError` and `NetworkError`, and verify catch-order (derived before base).

## Advanced

**A1. Transactional balance transfer.** Write `transfer(Account& from, Account& to, long cents)` providing the strong exception guarantee even if `to.deposit` throws after `from.withdraw` succeeds.

## Debugging exercise

```cpp
bool init_system() { /* ... */ return true; }

int main() {
    assert(init_system()); // BUG in release builds!
}
```

**What is wrong?** When compiled with `-DNDEBUG` (standard Release mode), `assert(...)` expands to `((void)0)`, so `init_system()` is never called at all! Always store the result in a variable first: `bool ok = init_system(); assert(ok);` (or handle the failure explicitly in production).

## Real-world scenario: payment ledger atomicity

Financial services pair copy-and-swap / rollback guards with custom exception hierarchies so a failure mid-transaction never leaves money deducted from one account without crediting the other. Adding `noexcept` to rollback helpers guarantees recovery itself cannot fail partway through.

## Self-check extension

Add a `LedgerAccount` case where `withdraw` throws `"insufficient funds"` and verify that `transfer` propagates the error without modifying `b`'s balance. Verify also that negative or zero transfer amounts throw cleanly before mutating either account.
""", code=[
    C("I2/A1 solutions: exception order and transactional rollback", r"""
#include <iostream>
#include <stdexcept>
#include <string>

struct AppError : std::runtime_error { using std::runtime_error::runtime_error; };
struct ConfigError : AppError { using AppError::AppError; };

class LedgerAccount {
public:
    LedgerAccount(std::string id, long balance, bool fail_deposit = false)
        : id_(std::move(id)), balance_(balance), fail_deposit_(fail_deposit) {}

    void withdraw(long cents) {
        if (cents <= 0 || cents > balance_) throw std::runtime_error("insufficient funds");
        balance_ -= cents;
    }
    void deposit(long cents) {
        if (fail_deposit_) throw std::runtime_error("account frozen");
        balance_ += cents;
    }
    long balance() const noexcept { return balance_; }
private:
    std::string id_;
    long balance_;
    bool fail_deposit_;
};

void transfer(LedgerAccount& from, LedgerAccount& to, long cents) {
    from.withdraw(cents);
    try {
        to.deposit(cents);
    } catch (...) {
        from.deposit(cents); // rollback
        throw;
    }
}

int main() {
    LedgerAccount a("A", 1000), b("B", 500, true);
    try {
        transfer(a, b, 300);
    } catch (const ConfigError& e) {
        std::cout << "Config: " << e.what() << '\n';
    } catch (const std::exception& e) {
        std::cout << "Transfer failed: " << e.what() << '\n';
    }
    std::cout << "Balances after rollback: A=" << a.balance() << " B=" << b.balance() << '\n';
}
""", r"""
Transfer failed: account frozen
Balances after rollback: A=1000 B=500
""", "When `b.deposit(300)` throws `\"account frozen\"`, `transfer` rolls back `a.deposit(300)` and rethrows (`throw;`), leaving both balances intact."),
])

quiz = L("Quiz: Exceptions and Debugging", 20, r"""
## Learning objectives

- Verify your understanding of exception catching, stack unwinding, `noexcept`, and assertions.
""", quiz=[
    Q("mcq", "How should exceptions normally be caught in C++?", 1,
      "Catching by `const&` preserves polymorphic error messages without slicing or extra copying.",
      options=["By value: catch (std::exception e)", "By const reference: catch (const std::exception& e)", "By pointer: catch (std::exception* e)", "With goto"]),
    Q("mcq", "What happens to `assert(do_work())` when compiled in Release mode (`-DNDEBUG`)?", 2,
      "With `NDEBUG` defined, `assert(...)` compiles to nothing, so `do_work()` is skipped completely.",
      options=["It throws std::runtime_error", "It runs do_work() and logs warnings", "The entire call to do_work() disappears", "It fails to compile"]),
    Q("truefalse", "When catching derived and base exception classes, the derived `catch` block must appear *before* the base `catch` block.", True,
      "`catch` blocks are tested top-to-bottom; putting `catch (const std::exception&)` first would intercept derived exceptions before their specific handler."),
    Q("fill", "Which keyword marks a function (such as a swap or move constructor) as guaranteed not to throw exceptions?", "noexcept",
      "`noexcept` lets callers and STL containers rely on non-throwing operations for strong exception safety."),
    Q("short", "Explain what the strong exception guarantee means for a function like `append_positive`.",
      "If the function throws an exception, the program state (the target container) remains completely unchanged, as if the call never happened.",
      "Often implemented by preparing changes on a temporary copy and swapping with `noexcept` `swap`."),
    Q("mcq", "Which compiler flags enable AddressSanitizer and UndefinedBehaviorSanitizer in GCC and Clang?", 1,
      "`-fsanitize=address,undefined` instruments binaries at compile time to catch out-of-bounds memory accesses, leaks, and undefined behaviour.",
      options=["-O3 -DNDEBUG", "-fsanitize=address,undefined", "-std=c++20 -pthread", "-Wall -Werror"]),
])

assignment = L("Assignment: Robust INI Config Parser", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- build a line-by-line parser that reports rich contextual errors via a custom `ConfigParseError`,
- use `noexcept` observer methods and catch-by-`const&` cleanly,
- recover per-line or fail atomically while preserving valid existing configuration state.

## Design and edge-case notes

An INI-style config line has `key=value` (ignoring blank lines and `#` comments). Reject lines without `=`, empty keys, duplicate keys, or invalid integer port/timeout values by throwing a `ConfigParseError` carrying the 1-based line number. Provide a strong-guarantee `load_config(std::map<std::string, std::string>& cfg, ...)` helper so failed reloads never leave a partially overwritten map.
""", assignment=A(
    "Robust INI Config Parser",
    r"""
Implement `ConfigParseError` (inheriting `std::runtime_error` with `int line() const noexcept`) and `parse_config` parsing multi-line `key=value` text with `#` comments, rejecting syntax/duplicate errors, and testing both a valid config and two malformed configs.
""",
    [
        "Define `ConfigParseError` storing the 1-based line number and exposing `int line() const noexcept`.",
        "Skip blank lines and lines starting with `#` (after trimming whitespace).",
        "Throw `ConfigParseError` if a non-comment line lacks `=`, has an empty key, or repeats an existing key.",
        "Implement `reload_config(std::map<std::string, std::string>& target, std::string_view text)` with the strong exception guarantee (prepare new map, then `target.swap(fresh)`).",
        "Include a `get_int(const std::map<std::string, std::string>&, std::string_view key, int min_v, int max_v)` helper that throws `std::out_of_range` or `std::invalid_argument` on missing/invalid numbers.",
    ],
    [("Custom exception with noexcept accessor", 20), ("Parsing comments, blanks, and errors", 30),
     ("Strong exception guarantee on reload", 20), ("Validated integer getter", 15),
     ("Zero warnings and clean test output", 15)],
    ["Use `std::istringstream` with `std::getline` to iterate lines while incrementing a `line_no` counter."],
    C("INI config parser reference solution", r"""
#include <cctype>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>

class ConfigParseError : public std::runtime_error {
public:
    ConfigParseError(int line, const std::string& msg)
        : std::runtime_error("line " + std::to_string(line) + ": " + msg), line_(line) {}
    int line() const noexcept { return line_; }
private:
    int line_;
};

std::string trim(std::string_view s) {
    std::size_t a = 0;
    while (a < s.size() && std::isspace(static_cast<unsigned char>(s[a]))) ++a;
    std::size_t b = s.size();
    while (b > a && std::isspace(static_cast<unsigned char>(s[b - 1]))) --b;
    return std::string(s.substr(a, b - a));
}

void reload_config(std::map<std::string, std::string>& target, const std::string& text) {
    std::map<std::string, std::string> fresh;
    std::istringstream iss(text);
    std::string raw;
    int line_no = 0;
    while (std::getline(iss, raw)) {
        ++line_no;
        std::string line = trim(raw);
        if (line.empty() || line[0] == '#') continue;
        auto eq = line.find('=');
        if (eq == std::string::npos) throw ConfigParseError(line_no, "missing '='");
        std::string key = trim(std::string_view(line).substr(0, eq));
        std::string val = trim(std::string_view(line).substr(eq + 1));
        if (key.empty()) throw ConfigParseError(line_no, "empty key");
        if (!fresh.emplace(std::move(key), std::move(val)).second) {
            throw ConfigParseError(line_no, "duplicate key");
        }
    }
    target.swap(fresh);
}

int get_int(const std::map<std::string, std::string>& cfg, const std::string& key, int lo, int hi) {
    auto it = cfg.find(key);
    if (it == cfg.end()) throw std::out_of_range("missing key: " + key);
    std::size_t pos = 0;
    int v = std::stoi(it->second, &pos);
    if (pos != it->second.size() || v < lo || v > hi) {
        throw std::invalid_argument("invalid int for " + key);
    }
    return v;
}

int main() {
    std::map<std::string, std::string> cfg;
    const std::string good = "# Server config\nhost = 127.0.0.1\nport = 8080\n";
    reload_config(cfg, good);
    std::cout << "Loaded host=" << cfg["host"] << " port=" << get_int(cfg, "port", 1, 65535) << '\n';

    const std::string bad_syntax = "host = localhost\nbad_line_without_equals\n";
    try {
        reload_config(cfg, bad_syntax);
    } catch (const ConfigParseError& e) {
        std::cout << "Caught parse error at line " << e.line() << ": " << e.what() << '\n';
    }
    std::cout << "Existing config preserved? host=" << cfg["host"] << '\n';

    const std::string bad_dup = "port = 80\nport = 443\n";
    try {
        reload_config(cfg, bad_dup);
    } catch (const ConfigParseError& e) {
        std::cout << "Caught duplicate at line " << e.line() << ": " << e.what() << '\n';
    }
}
""", r"""
Loaded host=127.0.0.1 port=8080
Caught parse error at line 2: line 2: missing '='
Existing config preserved? host=127.0.0.1
Caught duplicate at line 2: line 2: duplicate key
""", "Validates INI parsing, catches syntax and duplicate-key errors with exact line numbers, and keeps `cfg` intact when reload fails."),
))

MODULE = M("Error Handling, Exceptions and Debugging",
           "Exceptions, stack unwinding, noexcept, strong exception guarantee, assertions, warnings and sanitizers.",
           [exceptions, debugging], [practice], [quiz, assignment])

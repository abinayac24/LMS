from h import L, C, Q, A, M
from links import links

multifile = L("Headers, Namespaces, Multi-File Builds and CMake", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- organize C++ projects into `.hpp` header declarations and `.cpp` implementation files,
- prevent double-inclusion bugs with `#pragma once` or include guards,
- prevent **One Definition Rule (ODR)** violations when sharing symbols across translation units,
- write a clean multi-target `CMakeLists.txt` with warnings and automated unit-test targets.

## Declarations vs definitions across files

Every `.cpp` file is compiled independently into an object file (`.o`), and the **linker** stitches them together into the final binary.
- **Header (`.hpp`):** holds class definitions, function declarations, `inline` / `constexpr` constants, and templates. Always start headers with `#pragma once`.
- **Source (`.cpp`):** includes its matching header first (`#include "math_utils.hpp"`) so the compiler checks that declarations and definitions match, and defines non-inline functions.

## Namespaces and anonymous namespaces

Put library code inside a `namespace project_name { ... }` to avoid name collisions. Never write `using namespace std;` inside a header file — it pollutes every `.cpp` file that includes your header! Inside a single `.cpp` file, wrap internal helper functions in an anonymous `namespace { ... }` (internal linkage) so they cannot collide with helpers in other `.cpp` files.

## Real-world application and common mistakes

Every production C++ repository separates public API headers in `include/` from implementation `.cpp` files in `src/` and wires targets cleanly in `CMakeLists.txt` so incremental rebuilds only recompile files whose headers actually changed.

- Defining a non-inline variable or function inside a `.hpp` included by two `.cpp` files -> linker `multiple definition` error (ODR violation).
- Circular `#include` between `A.hpp` and `B.hpp` -> break cycles using forward declarations (`class B;`) when only pointers/references are needed.
- Writing `using namespace std;` in a `.hpp` file, leaking standard names into every consumer translation unit.
""", code=[
    C("Namespaces and simulated header/implementation separation", r"""
#include <iostream>
#include <string>
#include <string_view>

namespace billing {
    // Public API (would live in billing.hpp)
    struct Invoice {
        std::string customer;
        long subtotal_cents;
    };
    long calculate_total_cents(const Invoice& inv, int tax_percent);
}

namespace {
    // Internal helper with file-local linkage
    long round_pct(long amount, int pct) {
        return (amount * pct + 50) / 100;
    }
}

namespace billing {
    // Implementation (would live in billing.cpp)
    long calculate_total_cents(const Invoice& inv, int tax_percent) {
        return inv.subtotal_cents + round_pct(inv.subtotal_cents, tax_percent);
    }
}

int main() {
    billing::Invoice inv{"Acme Corp", 12500};
    std::cout << inv.customer << " total cents: "
              << billing::calculate_total_cents(inv, 18) << '\n';
}
""", r"""
Acme Corp total cents: 14750
""", "Demonstrates clean namespace API separation and an anonymous namespace for private translation-unit helpers."),
    C("Production CMakeLists.txt layout with library and test target", r"""
cmake_minimum_required(VERSION 3.20)
project(expense_cli LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(ledger STATIC src/ledger.cpp)
target_include_directories(ledger PUBLIC include)
target_compile_options(ledger PRIVATE -Wall -Wextra -Wpedantic)

add_executable(expense_app src/main.cpp)
target_link_libraries(expense_app PRIVATE ledger)

enable_testing()
add_executable(ledger_tests tests/ledger_tests.cpp)
target_link_libraries(ledger_tests PRIVATE ledger)
add_test(NAME LedgerUnitTests COMMAND ledger_tests)
""", None, lang="cmake", norun="CMake build configuration file (evaluated by cmake, not g++)"),
], links=links("namespace", "cmake", "gccwarn"))

cli_design = L("Building Real-World CLI Applications and Unit Tests", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- parse command-line flags (`argc`/`argv`) cleanly into a typed `Options` struct with helpful error exit codes,
- separate pure domain logic from console I/O so business rules are trivially unit-testable,
- write deterministic self-verifying unit test suites with clear failure diagnostics.

## Separating logic from I/O

If your calculation logic calls `std::cin` and `std::cout` directly inside every function, testing edge cases automatically becomes painful. Instead, structure CLI apps in two layers:
1. **Core library** (pure classes/functions operating on strings, streams, and structs).
2. **CLI shell** (`main(int argc, char** argv)` parses flags, opens files, calls core functions, formats output, and returns `0` on success or non-zero on error).

## Real-world application and common mistakes

Professional C++ CLI tools (`rg`, `clang-format`, `cmake`) follow POSIX exit codes (`0` = ok, `1` = runtime error, `2` = bad CLI usage) and send errors to `std::cerr` rather than `std::cout` so piped output stays clean. Separating argument parsing (`parse_args`) from domain operations allows automated unit tests to verify invalid flags, missing arguments, and boundary values directly without spawning subprocesses.

Avoid hardcoding file paths, ignoring unknown `--flags`, or reading `argv[i + 1]` without checking `i + 1 < argc` first (which crashes with an out-of-bounds read when a user passes `--limit` as the final argument!). Always pair `--help` output with concise examples so users and scripts discover required flags quickly. Finally, verify exit status codes in automated tests: return `0` on success, `1` when an input file fails to open or parse, and `2` when CLI arguments are invalid or incomplete, matching standard UNIX conventions.
""", code=[
    C("Testable CLI argument parser and mini test runner", r"""
#include <cassert>
#include <iostream>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

struct CliOptions {
    bool verbose = false;
    int limit = 10;
    std::string input_file;
};

std::optional<CliOptions> parse_args(const std::vector<std::string_view>& args, std::string& err) {
    CliOptions opt;
    for (std::size_t i = 1; i < args.size(); ++i) {
        if (args[i] == "--verbose" || args[i] == "-v") {
            opt.verbose = true;
        } else if (args[i] == "--limit" && i + 1 < args.size()) {
            opt.limit = std::stoi(std::string(args[++i]));
        } else if (!args[i].empty() && args[i][0] == '-') {
            err = "unknown option: " + std::string(args[i]);
            return std::nullopt;
        } else {
            opt.input_file = std::string(args[i]);
        }
    }
    if (opt.input_file.empty()) {
        err = "missing input file";
        return std::nullopt;
    }
    return opt;
}

int main(int argc, char* argv[]) {
    std::vector<std::string_view> args(argv, argv + argc);
    std::string err;
    auto opt = parse_args(args, err);
    if (!opt) {
        std::cerr << "Error: " << err << '\n';
        return 2;
    }
    std::cout << "file=" << opt->input_file << " limit=" << opt->limit
              << " verbose=" << std::boolalpha << opt->verbose << '\n';
}
""", r"""
file=server.log limit=25 verbose=true
""", "Accepts `argc`/`argv`, flags `--verbose` and `--limit`, and prints parsed options cleanly.", args=["--verbose", "--limit", "25", "server.log"]),
], links=links("clang", "cmake"))

practice = L("Practice: Modular C++ & Testing Exercises", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- organize cohesive domain modules inside namespaces with clean public/private boundaries,
- write lightweight automated unit tests that verify both normal and error paths,
- diagnose ODR linker violations and header-pollution mistakes.

## Beginner

**B1. Usage & flag validation.** Extend a CLI parser to reject negative `--limit` values with exit status `2`.

## Intermediate

**I1. Deterministic unit-test macro/helper.** Write a tiny `TEST_EQ(actual, expected)` helper that counts passed/failed assertions and returns `1` from `main` if any test fails.

## Advanced

**A1. Modular URL query-string parser.** Put `parse_query` inside `namespace net::http` accepting `"page=2&sort=asc&tag=cpp"` and returning `std::map<std::string, std::string>`, backed by unit tests.

## Debugging exercise

```cpp
// In math_utils.hpp (included by main.cpp and helper.cpp):
int global_counter = 0; // BUG: non-inline variable definition in header!
int square(int x) { return x * x; } // BUG: non-inline function definition in header!
```

**What is wrong?** Including this header in two `.cpp` files defines `global_counter` and `square` twice, causing a linker **One Definition Rule (ODR)** `multiple definition` error. Move `square`'s body to `math_utils.cpp` (or mark `inline`), and declare `extern int global_counter;` in the header (or `inline int global_counter = 0;` in C++17+).

## Real-world scenario: testable microservice core

High-reliability services compile domain logic into a static CMake library linked by both the production executable and a fast GoogleTest/Catch2 unit-test executable that runs in milliseconds on every commit. Adding `-Wall -Wextra -Werror` in CI keeps warnings from accumulating unnoticed over time.

## Self-check extension

Add URL percent-decoding for `%20` -> space inside `net::http::parse_query` and add two unit assertions verifying `"q=hello%20world"` parses cleanly. Verify also that keys with missing values (`"flag="`) produce an empty string rather than throwing out-of-range substring exceptions.
""", code=[
    C("I1/A1 solutions: unit-test harness and namespace query parser", r"""
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <string_view>

namespace net::http {
std::map<std::string, std::string> parse_query(std::string_view qs) {
    std::map<std::string, std::string> params;
    std::istringstream iss{std::string(qs)};
    std::string pair;
    while (std::getline(iss, pair, '&')) {
        if (pair.empty()) continue;
        auto eq = pair.find('=');
        if (eq == std::string::npos) params[pair] = "";
        else params[pair.substr(0, eq)] = pair.substr(eq + 1);
    }
    return params;
}
} // namespace net::http

int main() {
    int passed = 0, failed = 0;
    auto check = [&](bool cond, const char* name) {
        if (cond) ++passed;
        else { ++failed; std::cout << "FAIL: " << name << '\n'; }
    };

    auto q1 = net::http::parse_query("page=2&sort=asc&tag=cpp");
    check(q1.size() == 3, "size is 3");
    check(q1["page"] == "2", "page == 2");
    check(q1["sort"] == "asc", "sort == asc");

    auto q2 = net::http::parse_query("flagonly&&k=v");
    check(q2.size() == 2 && q2["flagonly"] == "" && q2["k"] == "v", "empty segment & bare flag");

    std::cout << "Passed: " << passed << ", Failed: " << failed << '\n';
    return failed == 0 ? 0 : 1;
}
""", r"""
Passed: 4, Failed: 0
""", "Exercises `net::http::parse_query` with a self-contained test counter returning 0 when all assertions succeed."),
])

quiz = L("Quiz: Multi-File Projects and CLI Architecture", 20, r"""
## Learning objectives

- Check your understanding of headers, `#pragma once`, ODR, namespaces, CMake, and CLI design.
""", quiz=[
    Q("mcq", "What happens when two `.cpp` files both `#include` a header that contains `int helper(int x) { return x + 1; }` without `inline`?", 2,
      "Each `.cpp` emits a strong definition of `helper`, causing a linker `multiple definition` ODR error.",
      options=["The compiler merges them automatically", "It compiles and runs faster", "The linker fails with a multiple definition (ODR) error", "The preprocessor removes the second copy"]),
    Q("mcq", "Why should `using namespace std;` NEVER appear at global scope inside a `.hpp` header file?", 1,
      "Every `.cpp` file that includes the header inherits all `std` names globally, causing silent name clashes.",
      options=["It slows down runtime performance", "It forces namespace pollution on every .cpp file that includes the header", "It disables C++20 features", "It causes memory leaks"]),
    Q("truefalse", "An anonymous `namespace { ... }` inside a `.cpp` file gives its contents internal linkage private to that translation unit.", True,
      "Symbols inside an unnamed namespace cannot conflict with identically named helpers in other `.cpp` files."),
    Q("fill", "Which CMake command defines an executable target from source files?", "add_executable",
      "`add_executable(name src1.cpp ...)` declares an executable binary target; `add_library` declares a library."),
    Q("short", "Why is separating core business logic from `std::cin`/`std::cout` valuable in CLI projects?",
      "Pure domain functions accepting parameters and returning structs/values can be tested automatically without fragile terminal piping.",
      "It also allows reusing the same core library in a GUI, server, or test suite."),
])

assignment = L("Assignment: Modular CLI Budget & Expense Analyzer", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- structure a namespace-isolated domain engine (`namespace ledger`) with clean separation from CLI argument handling,
- parse flags (`--category <name>`, `--min <amount>`) and load transaction data from a CSV file,
- include deterministic self-tests verifying filtering and summary totals.

## Design and edge-case notes

Read `transactions.csv` (`id,category,amount`), support optional filtering by category (`--category Food`) and minimum amount (`--min 20.0`), print matching rows and totals formatted to 2 decimals, and run built-in unit checks first so regressions fail immediately before processing input.
""", assignment=A(
    "Modular CLI Budget & Expense Analyzer",
    r"""
Build a modular CLI expense analyzer organized under `namespace ledger` with `parse_flags`, `load_transactions`, `summarize`, and unit assertions, invoked with CLI arguments `--category Cloud --min 50` against `transactions.csv`.
""",
    [
        "Place domain types (`Transaction`, `Summary`) and functions inside `namespace ledger`.",
        "Parse CLI flags `--category <cat>` and `--min <amt>` safely (handle missing flag arguments with non-zero exit).",
        "Read `transactions.csv` (`id,category,amount`) and filter matching entries.",
        "Print matched transaction count, total amount, and highest single expense to 2 decimal places.",
        "Include a `run_unit_tests()` check invoked at startup (or via `--test`) verifying edge cases like empty filter results.",
    ],
    [("Namespace domain separation", 20), ("CLI flag parsing & validation", 25),
     ("CSV loading and filtering", 25), ("Built-in unit tests", 15),
     ("Zero warnings and exact formatting", 15)],
    ["Pass `argc`/`argv` into `parse_cli(int argc, char* argv[])` and test filtering against a small in-memory vector in `run_unit_tests()`."],
    C("CLI expense analyzer reference solution", r"""
#include <cassert>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <optional>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

namespace ledger {

struct Transaction {
    int id;
    std::string category;
    double amount;
};

struct FilterOptions {
    std::string file;
    std::optional<std::string> category;
    double min_amount = 0.0;
};

struct Summary {
    std::size_t count = 0;
    double total = 0.0;
    double max_amount = 0.0;
};

std::vector<Transaction> filter_tx(const std::vector<Transaction>& all,
                                   const std::optional<std::string>& cat,
                                   double min_amount) {
    std::vector<Transaction> out;
    for (const auto& t : all) {
        if (cat && t.category != *cat) continue;
        if (t.amount < min_amount) continue;
        out.push_back(t);
    }
    return out;
}

Summary summarize(const std::vector<Transaction>& items) {
    Summary s;
    for (const auto& t : items) {
        ++s.count;
        s.total += t.amount;
        if (t.amount > s.max_amount) s.max_amount = t.amount;
    }
    return s;
}

std::vector<Transaction> load_csv(const std::string& path) {
    std::ifstream in(path);
    std::vector<Transaction> out;
    std::string line;
    std::getline(in, line); // header
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        std::istringstream row(line);
        std::string id_s, cat, amt_s;
        if (std::getline(row, id_s, ',') && std::getline(row, cat, ',') && std::getline(row, amt_s)) {
            out.push_back({std::stoi(id_s), cat, std::stod(amt_s)});
        }
    }
    return out;
}

} // namespace ledger

void run_unit_tests() {
    std::vector<ledger::Transaction> sample{{1, "Cloud", 40.0}, {2, "Cloud", 120.0}, {3, "Food", 25.0}};
    auto f = ledger::filter_tx(sample, std::string("Cloud"), 50.0);
    assert(f.size() == 1 && f[0].id == 2);
    auto s = ledger::summarize(f);
    assert(s.count == 1 && s.total == 120.0 && s.max_amount == 120.0);
    auto empty_sum = ledger::summarize({});
    assert(empty_sum.count == 0 && empty_sum.total == 0.0);
}

int main(int argc, char* argv[]) {
    run_unit_tests();
    ledger::FilterOptions opt;
    for (int i = 1; i < argc; ++i) {
        std::string_view arg = argv[i];
        if (arg == "--category" && i + 1 < argc) opt.category = argv[++i];
        else if (arg == "--min" && i + 1 < argc) opt.min_amount = std::stod(argv[++i]);
        else opt.file = std::string(arg);
    }
    if (opt.file.empty()) {
        std::cerr << "Usage: analyzer [--category CAT] [--min AMT] <file.csv>\n";
        return 2;
    }

    auto all = ledger::load_csv(opt.file);
    auto matched = ledger::filter_tx(all, opt.category, opt.min_amount);
    auto sum = ledger::summarize(matched);

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Unit tests: OK\n";
    std::cout << "Matched: " << sum.count << ", Total: " << sum.total
              << ", Max: " << sum.max_amount << '\n';
}
""", r"""
Unit tests: OK
Matched: 2, Total: 235.00, Max: 145.25
""", "Runs internal unit tests first, parses `--category Cloud --min 50 transactions.csv`, and prints filtered summary.",
      args=["--category", "Cloud", "--min", "50", "transactions.csv"],
      extra_files={"transactions.csv": "id,category,amount\n1,Cloud,35.00\n2,Food,18.50\n3,Cloud,145.25\n4,Cloud,89.75\n5,Travel,210.00\n"}),
))

MODULE = M("Multi-File Projects, CMake and CLI Design",
           "Header/source separation, pragma once, ODR rules, namespaces, CMake builds, CLI flags and unit testing.",
           [multifile, cli_design], [practice], [quiz, assignment])

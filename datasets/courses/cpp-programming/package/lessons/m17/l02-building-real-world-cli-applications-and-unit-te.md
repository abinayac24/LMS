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

#### Example: Testable CLI argument parser and mini test runner

```cpp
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
```

Expected output:

```text
file=server.log limit=25 verbose=true
```

Accepts `argc`/`argv`, flags `--verbose` and `--limit`, and prints parsed options cleanly.

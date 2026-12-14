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

#### Example: I1/A1 solutions: unit-test harness and namespace query parser

```cpp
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
```

Expected output:

```text
Passed: 4, Failed: 0
```

Exercises `net::http::parse_query` with a self-contained test counter returning 0 when all assertions succeed.

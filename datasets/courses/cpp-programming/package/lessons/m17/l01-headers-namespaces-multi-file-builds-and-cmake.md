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

#### Example: Namespaces and simulated header/implementation separation

```cpp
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
```

Expected output:

```text
Acme Corp total cents: 14750
```

Demonstrates clean namespace API separation and an anonymous namespace for private translation-unit helpers.

#### Example: Production CMakeLists.txt layout with library and test target

```cmake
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
```

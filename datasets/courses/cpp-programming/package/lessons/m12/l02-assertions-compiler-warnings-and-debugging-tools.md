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

#### Example: static_assert, runtime validation and strong exception guarantee

```cpp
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
```

Expected output:

```text
Caught: batch contains non-positive value
nums unchanged, size=2: 10 20
```

Modifying a `staging` copy and calling `noexcept` `target.swap(staging)` at the end gives the strong exception guarantee: `nums` stays `{10, 20}` when `-5` triggers an exception.

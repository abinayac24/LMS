## Learning objectives

By the end of this lesson you will be able to:

- synthesize core C++ principles across memory, OOP, templates, STL, RAII, and concurrency,
- answer common C++ technical interview questions clearly with concrete code examples,
- apply a pre-commit code-review checklist to catch lifetime, performance, and safety bugs.

## Big-picture C++ mental model

Modern C++ rests on four interlocking pillars:
1. **Value semantics & RAII**: prefer stack/value objects (`std::string`, `std::vector`, `std::unique_ptr`) whose destructors release resources deterministically.
2. **Zero-overhead abstractions**: templates, `constexpr`, `std::string_view`, and `std::ranges` express intent cleanly without runtime penalties unless you opt into `virtual` dispatch or `std::function`.
3. **Explicit ownership & const correctness**: pass read-only views by `const T&` or `std::string_view`, transfer exclusive ownership via `std::unique_ptr` and `std::move`, and mark observer methods `const`.
4. **Standard library first**: reach for `<algorithm>`, `<numeric>`, `std::map`/`unordered_map`, `std::optional`, and `std::scoped_lock` before writing custom low-level machinery.

## High-frequency interview topics

- **Pointer vs Reference**: references cannot be null or reseated; pointers can be `nullptr` and reassigned.
- **Virtual destructor**: mandatory whenever deleting derived objects through a `Base*`.
- **`std::vector` vs `std::list`**: contiguous cache-friendly memory beats linked-list pointer chasing in almost every workload.
- **Rule of Zero vs Five**: delegate ownership to smart pointers/containers whenever possible; if managing raw resources manually, define or `= delete` all five special members.
- **Data race vs race condition**: a data race is unsynchronized concurrent access with a write (undefined behaviour in C++); a race condition is a logical ordering bug even when individual operations are mutex-protected.

#### Example: Idiomatic modern C++20 mini-checklist in action

```cpp
#include <algorithm>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

class Service {
public:
    virtual ~Service() = default;
    virtual std::string_view name() const noexcept = 0;
};

class CacheService final : public Service {
public:
    std::string_view name() const noexcept override { return "CacheService"; }
};

std::optional<int> find_index(const std::vector<int>& v, int target) {
    auto it = std::find(v.begin(), v.end(), target);
    if (it == v.end()) return std::nullopt;
    return static_cast<int>(it - v.begin());
}

int main() {
    std::unique_ptr<Service> svc = std::make_unique<CacheService>();
    std::cout << "Running: " << svc->name() << '\n';

    std::vector<int> ids{101, 205, 309, 412};
    if (auto idx = find_index(ids, 309)) {
        std::cout << "Found 309 at index " << *idx << '\n';
    }
}
```

Expected output:

```text
Running: CacheService
Found 309 at index 2
```

Combines `virtual ~Service()`, `final`, `override`, `noexcept`, `std::string_view`, `std::unique_ptr`, `std::optional`, and `std::find` in 25 lines.

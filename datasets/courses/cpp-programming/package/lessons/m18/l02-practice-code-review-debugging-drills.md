## Learning objectives

By the end of this practice lesson you will be able to:

- audit C++ snippets for dangling views, object slicing, missing `const`, and unsafe concurrency,
- refactor legacy raw-pointer C++ into safe, idiomatic C++20.

## Code review drills

Review each pattern carefully and understand *why* the naive version fails before adopting the modern C++20 fix:

1. **Dangling view**: returning `std::string_view` bound to a local `std::string` creates an immediate use-after-free bug -> always return `std::string` by value when the function owns or builds the text.
2. **Object slicing**: writing `for (Shape s : shapes)` copies only the `Base` slice and destroys polymorphic behaviour -> iterate by `for (const auto& s : shapes)` (or store `std::unique_ptr<Shape>`).
3. **Missing virtual destructor**: `class Base { virtual void f(); };` skips derived cleanup when deleted via `Base*` -> declare `virtual ~Base() = default;`.
4. **Map insertion on read**: `if (m[k] == 0)` mutates the map by inserting missing keys -> use `m.contains(k)` or `if (auto it = m.find(k); it != m.end() && it->second == 0)`.
5. **Side effects in assert**: `assert(save());` disappears completely under `-DNDEBUG` release builds -> execute `bool ok = save();` unconditionally and handle failures explicitly.

## Real-world refactoring drill

Modernizing a legacy `Item* create_item()` + manual `delete` loop into `std::vector<std::unique_ptr<Item>>` eliminates manual `delete` bookkeeping, prevents leaks if an exception is thrown mid-loop, and communicates ownership directly in the function signature. Apply the same checklist before merging any C++ pull request: check ownership, check `const`, check exception safety, and compile with `-Wall -Wextra`. Developing the habit of reading compiler diagnostics carefully and running sanitizers on small test inputs prevents the most expensive memory and lifetime bugs long before production deployment.

#### Example: Before/after refactoring: safe polymorphic registry

```cpp
#include <iostream>
#include <memory>
#include <string>
#include <vector>

struct Plugin {
    virtual ~Plugin() = default;
    virtual std::string run() const = 0;
};

struct UpperPlugin final : Plugin {
    std::string run() const override { return "UPPER_OK"; }
};

struct AuditPlugin final : Plugin {
    std::string run() const override { return "AUDIT_OK"; }
};

int main() {
    std::vector<std::unique_ptr<Plugin>> plugins;
    plugins.push_back(std::make_unique<UpperPlugin>());
    plugins.push_back(std::make_unique<AuditPlugin>());

    for (const auto& p : plugins) {
        std::cout << p->run() << '\n';
    }
}
```

Expected output:

```text
UPPER_OK
AUDIT_OK
```

Zero raw `new`/`delete`, virtual destructor ensures derived cleanup, and `const auto&` prevents copying `unique_ptr`.

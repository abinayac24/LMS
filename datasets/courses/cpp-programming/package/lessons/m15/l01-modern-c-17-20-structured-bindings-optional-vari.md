## Learning objectives

By the end of this lesson you will be able to:

- simplify declarations with `auto` and structured bindings (`auto [key, val] = ...`),
- model "value or nothing" cleanly with `std::optional<T>` instead of sentinel `-1` or `nullptr`,
- model closed sum types safely with `std::variant` and `std::visit`,
- compose readable lazy data pipelines with C++20 `<ranges>` (`std::views::filter`, `transform`, `take`).

## Expressive vocabulary types

Modern C++ replaces error-prone conventions (magic `-1` return codes, raw `union`s without tags) with type-safe vocabulary types:
- **`std::optional<T>`** (`<optional>`): represents either a `T` or `std::nullopt`. Check `if (opt)` or call `opt.value_or(default_val)`.
- **`std::variant<Ts...>`** (`<variant>`): a type-safe tagged union holding exactly one of the listed types at any time. Inspect it with `std::holds_alternative` or `std::visit`.
- **`std::ranges` and `std::views`** (`<ranges>`, C++20): pipe views with `|` without allocating intermediate `std::vector`s!

## Real-world application and common mistakes

Configuration loaders, parser combinators, and compilers use `std::optional` for lookups that may miss, `std::variant` for AST node payloads or JSON values without heap allocation, and `std::ranges` pipelines to express data filtering cleanly in one pass.

- Dereferencing an empty `std::optional` with `*opt` without checking `if (opt)` first (undefined behaviour; use `.value()` if you want an exception or `.value_or(...)`).
- Using `auto` where the type becomes misleading or makes an unintended copy (prefer `const auto&` in range loops over heavy objects).
- Creating a `std::views` pipeline over a temporary container (`get_vec() | std::views::filter(...)`) and storing the view after the temporary dies — views borrow from their underlying range and do not own elements.

#### Example: Structured bindings, optional, variant and C++20 ranges

```cpp
#include <iostream>
#include <optional>
#include <ranges>
#include <string>
#include <variant>
#include <vector>

std::optional<int> parse_positive(const std::string& s) {
    try {
        std::size_t pos = 0;
        int v = std::stoi(s, &pos);
        if (pos == s.size() && v > 0) return v;
    } catch (...) {}
    return std::nullopt;
}

using Event = std::variant<int, std::string>;

int main() {
    for (const char* raw : {"42", "-5", "abc"}) {
        auto res = parse_positive(raw);
        std::cout << raw << " -> " << (res ? std::to_string(*res) : "none") << '\n';
    }

    std::vector<Event> events{200, std::string("connected"), 404};
    for (const auto& ev : events) {
        std::visit([](const auto& x) { std::cout << "event: " << x << '\n'; }, ev);
    }

    std::vector<int> nums{1, 2, 3, 4, 5, 6, 7, 8};
    auto view = nums
              | std::views::filter([](int n) { return n % 2 == 0; })
              | std::views::transform([](int n) { return n * 10; })
              | std::views::take(3);

    std::cout << "Ranges pipeline:";
    for (int v : view) std::cout << ' ' << v;
    std::cout << '\n';
}
```

Expected output:

```text
42 -> 42
-5 -> none
abc -> none
event: 200
event: connected
event: 404
Ranges pipeline: 20 40 60
```

`std::views::filter | transform | take` evaluates lazily with zero intermediate vectors, producing `20 40 60`.

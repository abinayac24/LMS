## Learning objectives

By the end of this lesson you will be able to:

- write concise lambda expressions `[captures](params) { body }`,
- choose cleanly between capture by value `[x]`, capture by reference `[&x]`, and init-captures `[n = expr]`,
- write generic lambdas using `auto` parameters,
- store heterogeneous callables in `std::function` when type erasure is needed.

## Anatomy of a lambda

A lambda creates an unnamed function object (closure) inline at the point of use:

| Capture | Meaning |
|---|---|
| `[]` | Captures nothing (stateless; converts to a plain function pointer too) |
| `[x, &y]` | Captures `x` by copy, `y` by reference |
| `[=]` / `[&]` | Default capture by copy / by reference (prefer explicit captures in non-trivial code!) |
| `[count = 0]` | C++14 init-capture (great for moving `unique_ptr` into a lambda) |

By default, a lambda's call operator is `const`, so value captures cannot be mutated unless you add `mutable`.

## Real-world application and common mistakes

GUI callbacks, async task queues, custom sort orders, and retry policies rely on lambdas. Compared to hand-written functor structs, lambdas keep filtering and transformation predicates right beside the algorithm call where readers can verify them at a glance. **Lifetime warning:** if a lambda capturing local variables by reference (`[&]`) outlives the enclosing function (for example stored in a callback list or thread), calling it later triggers dangling-reference undefined behaviour! Capture by value when storing callbacks beyond the current scope, and prefer explicit capture lists over blanket `[=]` or `[&]` so dependencies stay obvious. Also remember that a `std::function` wrapper may allocate heap memory for large captures, whereas passing a lambda directly to a template parameter (`auto fn` or `Pred`) incurs zero overhead. In C++20, stateless lambdas with empty capture `[]` are even default-constructible and assignable, making them usable directly as comparators inside `std::set` or `std::map`.

#### Example: Captures, generic lambdas and std::function callbacks

```cpp
#include <algorithm>
#include <functional>
#include <iostream>
#include <string>
#include <vector>

int main() {
    int threshold = 5;
    std::vector<std::string> names{"Ada", "Bjarne", "Grace", "Linus", "Ken"};

    auto long_count = std::count_if(names.begin(), names.end(),
                                    [threshold](const std::string& s) {
                                        return static_cast<int>(s.size()) >= threshold;
                                    });
    std::cout << "Names >= " << threshold << " chars: " << long_count << '\n';

    // Generic lambda (C++14) + mutable init-capture
    auto make_counter = [n = 0]() mutable { return ++n; };
    std::cout << "Counter: " << make_counter() << ' ' << make_counter() << ' ' << make_counter() << '\n';

    // Storing callables in std::function
    std::vector<std::function<int(int)>> pipeline{
        [](int x) { return x + 10; },
        [](int x) { return x * 2; },
    };
    int val = 5;
    for (const auto& fn : pipeline) val = fn(val);
    std::cout << "Pipeline result: " << val << '\n';
}
```

Expected output:

```text
Names >= 5 chars: 3
Counter: 1 2 3
Pipeline result: 30
```

`threshold` is captured by value. `make_counter` uses a `mutable` init-capture `[n = 0]` to keep internal counter state across calls.

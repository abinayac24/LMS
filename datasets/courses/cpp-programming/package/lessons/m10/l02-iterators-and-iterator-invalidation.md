## Learning objectives

By the end of this lesson you will be able to:

- explain how iterators decouple containers from algorithms using half-open ranges `[begin, end)`,
- distinguish input, forward, bidirectional, and random-access iterators,
- erase elements safely while iterating without invalidating the loop iterator,
- recognise operations that invalidate `vector` vs `map` iterators.

## Half-open ranges `[begin, end)`

Every STL container exposes `.begin()` (pointing to the first element) and `.end()` (pointing **one past** the last element). When a container is empty, `begin() == end()`. Random-access iterators (`vector`, `deque`, `array`) support `it + 3` and `it2 - it1`; bidirectional iterators (`list`, `map`, `set`) only support `++it` and `--it`.

## Iterator invalidation rules

- **`std::vector`**: `push_back` that triggers reallocation invalidates **all** iterators, pointers, and references into the vector. `erase(it)` invalidates `it` and everything after it, returning the next valid iterator (`it = v.erase(it);`).
- **`std::map` / `std::set` / `std::list`**: inserting does NOT invalidate existing iterators, and erasing only invalidates the erased element's iterator.

## Real-world application and common mistakes

Never erase from a container inside a range-based `for (int x : v)` loop! Range-for caches `.end()` at the start of the loop, so erasing elements invalidates the hidden loop iterators and leads to crashes or skipped elements. For removing matching elements cleanly in C++20, prefer `std::erase_if(container, predicate)` (works on `vector`, `map`, `set`, `string`, `deque`). When you only need to traverse without mutating, prefer `const auto&` or `cbegin()`/`cend()` so accidental writes fail to compile. Also remember that `std::vector::clear()` reduces `size()` to zero while preserving `capacity()`, whereas calling `shrink_to_fit()` requests returning excess heap memory to the allocator.

#### Example: Iterator navigation, reverse iterators and safe C++20 erase_if

```cpp
#include <iostream>
#include <map>
#include <string>
#include <vector>

int main() {
    std::vector<int> v{10, 15, 20, 25, 30};
    // Manual erase loop returning next valid iterator
    for (auto it = v.begin(); it != v.end();) {
        if (*it % 10 != 0) it = v.erase(it);
        else ++it;
    }
    std::cout << "After manual erase:";
    for (auto rit = v.rbegin(); rit != v.rend(); ++rit) {
        std::cout << ' ' << *rit;
    }
    std::cout << '\n';

    std::map<std::string, int> scores{{"Ana", 92}, {"Ben", 45}, {"Cara", 81}, {"Dan", 50}};
    std::erase_if(scores, [](const auto& kv) { return kv.second < 60; });
    std::cout << "Passing students:";
    for (const auto& [name, sc] : scores) {
        std::cout << ' ' << name << '(' << sc << ')';
    }
    std::cout << '\n';
}
```

Expected output:

```text
After manual erase: 30 20 10
Passing students: Ana(92) Cara(81)
```

`v.erase(it)` returns the iterator to the element following the removed one. `rbegin()`/`rend()` iterate backward, and C++20 `std::erase_if` removes failing entries from `std::map` in one line.

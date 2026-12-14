## Learning objectives

By the end of this lesson you will be able to:

- explain what a memory address is and inspect addresses with the address-of operator `&`,
- declare and use lvalue references (`T&` and `const T&`) as function parameters and aliases,
- declare, dereference (`*`), and safely check pointers (`nullptr`),
- choose cleanly between passing by value, `const&`, `&`, and pointer.

## References: aliases to existing objects

A reference (`int& r = x;`) is **another name for an existing variable**. It must be initialized when declared, cannot be `null`, and cannot be reseated to refer to another object later.

Passing large objects like `std::vector` or `std::string` by `const T&` gives you both speed (no copy) and safety (cannot modify the caller's data). Passing by `T&` lets a helper function intentionally update the caller's variable (such as `swap_ints(a, b)`).

## Pointers: variables that hold addresses

A pointer (`int* p = &x;`) stores the **memory address** of another object (or `nullptr` if it points to nothing). Unlike a reference, a pointer:
- can be `nullptr` ("no object"),
- can be reassigned to point elsewhere,
- must be dereferenced with `*p` (or `p->member` for structs/classes) to read or write the target.

Always initialize pointers (`int* p = nullptr;`) and check `if (p != nullptr)` (or `if (p)`) before dereferencing. Dereferencing `nullptr` triggers undefined behaviour and usually crashes the process immediately.

## Real-world application and common mistakes

Pointers and references appear everywhere in systems code: non-owning optional search results return `const T*` (`nullptr` when absent), while mutating helpers accept `T&`. Avoid returning a reference or pointer to a local stack variable (dangling reference/pointer), never leave a pointer uninitialized, and declare one pointer per line (`int* p = nullptr;`) so you don't accidentally declare a non-pointer in `int* a, b;`.

#### Example: References and nullable search pointers

```cpp
#include <iostream>
#include <string>
#include <vector>

void swap_ints(int& a, int& b) {
    int tmp = a;
    a = b;
    b = tmp;
}

const std::string* find_first_long(const std::vector<std::string>& words, std::size_t min_len) {
    for (const std::string& w : words) {
        if (w.size() >= min_len) return &w;
    }
    return nullptr;
}

int main() {
    int x = 10, y = 25;
    int& alias = x;
    alias = 15;
    std::cout << "x=" << x << " y=" << y << '\n';
    swap_ints(x, y);
    std::cout << "after swap: x=" << x << " y=" << y << '\n';

    std::vector<std::string> items{"hi", "cpp", "systems", "ok"};
    if (const std::string* found = find_first_long(items, 5)) {
        std::cout << "found: " << *found << " (len " << found->size() << ")\n";
    }
    const std::string* missing = find_first_long(items, 20);
    std::cout << "missing is null: " << std::boolalpha << (missing == nullptr) << '\n';
}
```

Expected output:

```text
x=15 y=25
after swap: x=25 y=15
found: systems (len 7)
missing is null: true
```

`alias` modifies `x` directly because it is an alias. `find_first_long` returns a non-owning pointer into the caller's vector, or `nullptr` if no match exists.

#### Example: Pointer arithmetic on contiguous buffers

```cpp
#include <array>
#include <iostream>

int sum_range(const int* begin, const int* end) {
    int total = 0;
    for (const int* p = begin; p != end; ++p) {
        total += *p;
    }
    return total;
}

int main() {
    std::array<int, 5> nums{10, 20, 30, 40, 50};
    const int* start = nums.data();
    const int* finish = start + nums.size();
    std::cout << "Total: " << sum_range(start, finish) << '\n';
    std::cout << "Middle three: " << sum_range(start + 1, finish - 1) << '\n';
}
```

Expected output:

```text
Total: 150
Middle three: 90
```

`p != end` and `++p` step one `int` at a time through contiguous memory; `end` points one past the last element, matching C++ iterator conventions.

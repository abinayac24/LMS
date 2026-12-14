## Learning objectives

By the end of this practice lesson you will be able to:

- write functions using reference parameters to return multiple computed results,
- safely traverse and mutate arrays using pointers without stepping out of bounds,
- audit manual `new[]`/`delete[]` code to eliminate leaks and dangling pointers.

## Beginner

**B1. Min-max via references.** Write `void min_max(const std::vector<int>& v, int& out_min, int& out_max)` and test it on `{8, 3, 15, 2, 11}`.

**B2. Safe increment.** Write `bool try_increment(int* p)` that adds 1 to `*p` and returns `true` when `p != nullptr`, or returns `false` safely when `p == nullptr`.

## Intermediate

**I1. In-place array reversal with two pointers.** Reverse a `std::array<int, 6>` using `int* left` and `int* right` pointers moving toward the middle.

**I2. Dynamic buffer resize.** Allocate a `new int[3]` array `{10, 20, 30}`, grow it manually into a `new int[5]` array `{10, 20, 30, 40, 50}`, free the old buffer, print all 5 elements, and free the new buffer.

## Advanced

**A1. Linear search returning pointer.** Implement `int* find_value(int* begin, int* end, int target)` that returns a pointer to the first matching element so the caller can overwrite it, or `nullptr` if absent.

## Debugging exercise

```cpp
int* make_five() {
    int x = 5;
    return &x; // BUG: x dies when make_five returns
}
```

**What is wrong?** `x` is a local variable on the stack; its lifetime ends when `make_five` returns. Dereferencing the returned pointer in the caller is undefined behaviour. Return `int` by value (or allocate dynamically with a smart pointer if heap lifetime is actually needed).

## Real-world scenario: telemetry packet parser

Embedded firmware delivers sensor frames as raw `const unsigned char*` byte buffers plus a length. Writing a bounds-checked `read_u16` helper that takes `(const unsigned char* data, std::size_t len, std::size_t offset, unsigned int& out)` prevents buffer over-reads on malformed packets.

#### Example: B1/B2/I1 solutions: references and two-pointer reversal

```cpp
#include <array>
#include <iostream>
#include <vector>

void min_max(const std::vector<int>& v, int& out_min, int& out_max) {
    out_min = out_max = v[0];
    for (int x : v) {
        if (x < out_min) out_min = x;
        if (x > out_max) out_max = x;
    }
}

bool try_increment(int* p) {
    if (!p) return false;
    ++(*p);
    return true;
}

int main() {
    int lo = 0, hi = 0;
    min_max({8, 3, 15, 2, 11}, lo, hi);
    std::cout << "min=" << lo << " max=" << hi << '\n';

    int v = 41;
    std::cout << std::boolalpha << try_increment(&v) << " v=" << v
              << ", null=" << try_increment(nullptr) << '\n';

    std::array<int, 6> a{1, 2, 3, 4, 5, 6};
    int* left = a.data();
    int* right = a.data() + a.size() - 1;
    while (left < right) {
        int tmp = *left;
        *left = *right;
        *right = tmp;
        ++left;
        --right;
    }
    for (int x : a) std::cout << x << ' ';
    std::cout << '\n';
}
```

Expected output:

```text
min=2 max=15
true v=42, null=false
6 5 4 3 2 1 
```

`try_increment` checks `if (!p)` before dereferencing `*p`. The two-pointer reversal swaps inward until `left >= right`.

#### Example: I2/A1 solutions: manual resize and mutable search pointer

```cpp
#include <iostream>

int* find_value(int* begin, int* end, int target) {
    for (int* p = begin; p != end; ++p) {
        if (*p == target) return p;
    }
    return nullptr;
}

int main() {
    int* buf = new int[3]{10, 20, 30};
    int* grown = new int[5]{};
    for (int i = 0; i < 3; ++i) grown[i] = buf[i];
    grown[3] = 40;
    grown[4] = 50;
    delete[] buf;
    buf = grown;

    if (int* hit = find_value(buf, buf + 5, 30)) {
        *hit = 35;
    }
    for (int i = 0; i < 5; ++i) std::cout << buf[i] << ' ';
    std::cout << '\n';
    delete[] buf;
}
```

Expected output:

```text
10 20 35 40 50 
```

After copying to `grown`, the old `buf` is released with `delete[]` before reassigning `buf = grown` so there is no leak.

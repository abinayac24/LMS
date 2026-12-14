## Learning objectives

By the end of this lesson you will be able to:

- explain why modern C++ prefers `std::array` and `std::vector` over raw C-style arrays,
- construct, index, resize, and iterate over `std::vector<T>` safely,
- distinguish `.size()`, `.capacity()`, `.reserve()`, and `.at()` vs `operator[]`,
- pass containers to functions by `const&` (read-only) or `&` (in-place modification).

## Why std::vector and std::array beat raw arrays

A raw C-style array (`int a[5]`) does not know its own length when passed to a function — it silently **decays** to a pointer (`int*`). That makes out-of-bounds bugs easy and forces you to pass a separate size parameter everywhere.

Modern C++ offers two safer alternatives in the standard library:

| Container | Header | Size fixed at compile time? | Knows `.size()`? | Typical use |
|---|---|---|---|---|
| `std::array<T, N>` | `<array>` | Yes | Yes | Small fixed buffers, RGB colours, 3D coordinates |
| `std::vector<T>` | `<vector>` | No (grows dynamically) | Yes | Default sequence container for almost everything |
| `T a[N]` (raw array) | built-in | Yes | No (decays to pointer) | Interfacing with legacy C APIs |

## Working with std::vector

`std::vector` stores elements contiguously in heap memory. Accessing element `i` takes constant time, and appending at the back with `push_back` or `emplace_back` takes amortized constant time.

- `v[i]` does **no bounds checking** (fast, undefined behaviour if `i >= v.size()`).
- `v.at(i)` checks bounds and throws `std::out_of_range` if invalid.
- `v.reserve(n)` pre-allocates capacity for at least `n` elements without changing `.size()`, avoiding repeated reallocations in tight loops.

## Common mistakes

- Calling `v.front()` or `v.back()` on an empty vector without checking `v.empty()` first.
- Using a signed `int` loop index when comparing against `v.size()` (which is `std::size_t`, unsigned), triggering `-Wsign-compare` warnings. Prefer range-based `for` or `std::size_t`.
- Confusing `v.resize(n)` (creates `n` elements) with `v.reserve(n)` (allocates raw capacity only; `size()` stays 0).

#### Example: std::array and std::vector basics

```cpp
#include <array>
#include <iostream>
#include <vector>

double mean(const std::vector<int>& values) {
    if (values.empty()) return 0.0;
    long long sum = 0;
    for (int v : values) sum += v;
    return static_cast<double>(sum) / static_cast<double>(values.size());
}

int main() {
    std::array<int, 3> rgb{255, 128, 64};
    std::cout << "RGB channels: " << rgb[0] << ", " << rgb[1] << ", " << rgb[2]
              << " (size " << rgb.size() << ")\n";

    std::vector<int> scores{82, 91, 76};
    scores.push_back(95);
    scores.push_back(88);

    std::cout << "Count: " << scores.size() << ", front: " << scores.front()
              << ", back: " << scores.back() << '\n';
    std::cout << "Mean score: " << mean(scores) << '\n';
}
```

Expected output:

```text
RGB channels: 255, 128, 64 (size 3)
Count: 5, front: 82, back: 88
Mean score: 86.4
```

`std::array<int, 3>` holds 3 stack-allocated integers and knows its `.size()`. `std::vector<int>` grows dynamically via `push_back` and is passed to `mean` by `const&` to avoid copying.

#### Example: Capacity vs size and 2D grids

```cpp
#include <iostream>
#include <vector>

int main() {
    std::vector<int> nums;
    nums.reserve(8);
    std::cout << "After reserve(8): size=" << nums.size()
              << ", capacity=" << nums.capacity() << '\n';

    for (int i = 1; i <= 5; ++i) nums.push_back(i * 10);
    std::cout << "After 5 pushes: size=" << nums.size()
              << ", at(2)=" << nums.at(2) << '\n';

    // 3x4 multiplication table stored as vector of vectors
    std::vector<std::vector<int>> grid(3, std::vector<int>(4, 0));
    for (std::size_t r = 0; r < grid.size(); ++r) {
        for (std::size_t c = 0; c < grid[r].size(); ++c) {
            grid[r][c] = static_cast<int>((r + 1) * (c + 1));
            std::cout << grid[r][c] << (c + 1 == grid[r].size() ? '\n' : ' ');
        }
    }
}
```

Expected output:

```text
After reserve(8): size=0, capacity=8
After 5 pushes: size=5, at(2)=30
1 2 3 4
2 4 6 8
3 6 9 12
```

`reserve(8)` allocates storage ahead of time while leaving `size()` at 0. Nested `std::vector<std::vector<int>>` represents a 2D table of arbitrary runtime dimensions.

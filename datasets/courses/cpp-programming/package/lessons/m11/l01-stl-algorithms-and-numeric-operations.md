## Learning objectives

By the end of this lesson you will be able to:

- replace hand-written loops with standard algorithms from `<algorithm>` and `<numeric>`,
- sort and search using `std::sort`, `std::stable_sort`, `std::binary_search`, and `std::lower_bound`,
- transform, filter, and reduce sequences using `std::transform`, `std::count_if`, `std::all_of`, and `std::accumulate`,
- pass custom predicates and projections cleanly (including C++20 `std::ranges::sort`).

## Why prefer STL algorithms over raw loops

Standard algorithms communicate **intent** in a single name (`std::find_if`, `std::any_of`, `std::partition`), eliminate off-by-one indexing mistakes, and are heavily tested for corner cases like empty ranges.

Common workhorses in `<algorithm>` and `<numeric>`:
- **Non-modifying:** `find`, `find_if`, `count_if`, `all_of`, `any_of`, `none_of`, `minmax_element`
- **Sorting & binary search:** `sort`, `stable_sort`, `partial_sort`, `lower_bound`
- **Transforming & reducing:** `transform`, `copy_if`, `accumulate` (or `reduce`), `iota`

## Real-world application and common mistakes

Analytics pipelines, game physics sorting, and text indexing rely on `<algorithm>` primitives because standard library implementations handle empty inputs, edge comparisons, and cache optimizations reliably.

- Calling `std::binary_search` or `std::lower_bound` on an **unsorted** range (undefined behaviour / wrong result).
- Forgetting to pre-allocate or pass `std::back_inserter(dest)` when writing output into an empty vector with `std::copy_if` or `std::transform`.
- Passing `0` (an `int`) instead of `0.0` (`double`) as the initial value to `std::accumulate` on a `vector<double>`, which truncates the sum to integer!
- Using `std::sort` when equal elements must keep their original relative order; reach for `std::stable_sort` instead.
- Passing `std::sort` an inconsistent comparator (e.g., `<=` instead of `<`, violating strict weak ordering), which can cause crashes or infinite loops.

#### Example: Sorting, searching, transforming and accumulating

```cpp
#include <algorithm>
#include <iostream>
#include <iterator>
#include <numeric>
#include <string>
#include <vector>

struct Product {
    std::string name;
    double price;
};

int main() {
    std::vector<Product> catalog{
        {"Keyboard", 79.50},
        {"Mouse", 29.00},
        {"Monitor", 249.99},
        {"Cable", 12.50},
    };

    std::sort(catalog.begin(), catalog.end(),
              [](const Product& a, const Product& b) { return a.price < b.price; });

    for (const auto& p : catalog) {
        std::cout << p.name << ": " << p.price << '\n';
    }

    std::vector<double> prices;
    std::transform(catalog.begin(), catalog.end(), std::back_inserter(prices),
                   [](const Product& p) { return p.price; });

    double total = std::accumulate(prices.begin(), prices.end(), 0.0);
    int under_50 = static_cast<int>(std::count_if(prices.begin(), prices.end(),
                                                  [](double x) { return x < 50.0; }));
    std::cout << "Total=" << total << ", under 50=" << under_50 << '\n';
}
```

Expected output:

```text
Cable: 12.5
Mouse: 29
Keyboard: 79.5
Monitor: 249.99
Total=370.99, under 50=2
```

`std::back_inserter(prices)` grows `prices` during `std::transform`. Passing `0.0` to `std::accumulate` preserves floating-point precision.

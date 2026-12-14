from h import L, C, Q, A, M
from links import links

algos = L("STL Algorithms and Numeric Operations", 45, r"""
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
""", code=[
    C("Sorting, searching, transforming and accumulating", r"""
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
""", r"""
Cable: 12.5
Mouse: 29
Keyboard: 79.5
Monitor: 249.99
Total=370.99, under 50=2
""", "`std::back_inserter(prices)` grows `prices` during `std::transform`. Passing `0.0` to `std::accumulate` preserves floating-point precision."),
], links=links("algorithm"))

lambdas = L("Lambda Expressions, Captures and std::function", 45, r"""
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
""", code=[
    C("Captures, generic lambdas and std::function callbacks", r"""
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
""", r"""
Names >= 5 chars: 3
Counter: 1 2 3
Pipeline result: 30
""", "`threshold` is captured by value. `make_counter` uses a `mutable` init-capture `[n = 0]` to keep internal counter state across calls."),
], links=links("lambda", "v:lambda"))

practice = L("Practice: Algorithms and Lambdas", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- compose `<algorithm>` and `<numeric>` calls with custom lambda predicates,
- partition, deduplicate, and aggregate datasets declaratively,
- spot `std::accumulate` truncation bugs and dangling lambda captures.

## Beginner

**B1. Filter and square.** Given `{1, 2, 3, 4, 5, 6}`, copy the even numbers into a new vector using `std::copy_if`, then square them in-place with `std::transform`.

## Intermediate

**I1. Sort then unique.** Given `{5, 2, 8, 2, 5, 1, 8}`, sort it and remove adjacent duplicates using the `std::unique` + `erase` idiom.

**I2. Partition pass/fail.** Use `std::stable_partition` to move scores `>= 60` before scores `< 60` while preserving relative order inside each group.

## Advanced

**A1. Top N with `partial_sort`.** Given 8 integer latencies, use `std::partial_sort` to put the 3 highest latencies at the front in descending order without sorting the entire vector.

## Debugging exercise

```cpp
std::vector<double> weights{1.4, 2.6, 3.5};
double total = std::accumulate(weights.begin(), weights.end(), 0); // BUG: prints 6 instead of 7.5!
```

**What is wrong?** The third argument `0` deduces `T = int`, so `std::accumulate` truncates every intermediate sum to `int` (`0 + 1.4 = 1`, `1 + 2.6 = 3`, `3 + 3.5 = 6`). Pass `0.0`.

## Real-world scenario: telemetry percentile & outlier pipeline

Observability dashboards sort latency samples with `std::nth_element` or `std::partial_sort` in $O(N)$ / $O(N \log K)$ to extract P95/P99 latency without paying for a full sort on millions of records. Pairing `std::stable_partition` with `std::accumulate` makes batch anomaly reporting concise and readable.

## Self-check extension

Replace `std::partial_sort` in the latency snippet with `std::nth_element` to find the median latency in average $O(N)$ time.
""", code=[
    C("B1/I1/I2/A1 solutions: STL algorithm pipeline", r"""
#include <algorithm>
#include <iostream>
#include <iterator>
#include <vector>

int main() {
    std::vector<int> nums{1, 2, 3, 4, 5, 6};
    std::vector<int> evens;
    std::copy_if(nums.begin(), nums.end(), std::back_inserter(evens),
                 [](int x) { return x % 2 == 0; });
    std::transform(evens.begin(), evens.end(), evens.begin(),
                   [](int x) { return x * x; });
    std::cout << "Squared evens:";
    for (int x : evens) std::cout << ' ' << x;
    std::cout << '\n';

    std::vector<int> dup{5, 2, 8, 2, 5, 1, 8};
    std::sort(dup.begin(), dup.end());
    dup.erase(std::unique(dup.begin(), dup.end()), dup.end());
    std::cout << "Unique sorted:";
    for (int x : dup) std::cout << ' ' << x;
    std::cout << '\n';

    std::vector<int> scores{45, 82, 59, 91, 70, 30};
    auto split = std::stable_partition(scores.begin(), scores.end(),
                                       [](int s) { return s >= 60; });
    std::cout << "Passing count: " << (split - scores.begin()) << '\n';

    std::vector<int> lat{18, 120, 42, 310, 95, 205, 64, 150};
    std::partial_sort(lat.begin(), lat.begin() + 3, lat.end(), std::greater<int>{});
    std::cout << "Top 3 latencies: " << lat[0] << ' ' << lat[1] << ' ' << lat[2] << '\n';
}
""", r"""
Squared evens: 4 16 36
Unique sorted: 1 2 5 8
Passing count: 3
Top 3 latencies: 310 205 150
""", "`std::unique` only shifts unique elements to the front and returns the new logical end, which must be passed to `erase`. `std::partial_sort` places the 3 largest values at `lat[0..2]`."),
])

quiz = L("Quiz: STL Algorithms and Lambdas", 20, r"""
## Learning objectives

- Assess your grasp of `<algorithm>`, `<numeric>`, lambda captures, and `std::function`.
""", quiz=[
    Q("mcq", "What must you do before calling `std::unique` to remove all duplicates from a `std::vector`?", 1,
      "`std::unique` only collapses *adjacent* equal elements, so the vector must be sorted first (and `erase` called afterwards).",
      options=["Call reserve()", "Sort the vector first", "Convert to std::list", "Pass std::back_inserter"]),
    Q("mcq", "What does `[&x, y]` mean in a lambda capture list?", 0,
      "`&x` captures `x` by reference, while `y` without `&` captures a copy of `y`.",
      options=["x by reference, y by value", "x by value, y by reference", "Both by reference", "Both by value"]),
    Q("truefalse", "A lambda with an empty capture list `[]` cannot mutate local variables from the enclosing scope.", True,
      "Empty capture `[]` captures nothing from the enclosing scope."),
    Q("output", "What does this snippet print?", 2,
      "`std::accumulate` with initial value `0` uses `int` addition, truncating `1.9` to `1` and `2.9` to `2`.",
      code=r"""
std::vector<double> v{1.9, 2.9};
std::cout << std::accumulate(v.begin(), v.end(), 0);
""", options=["4.8", "5", "3", "Compile error"]),
    Q("short", "Why is capturing local variables by `[&]` dangerous if the lambda is returned from the function or sent to a background thread?",
      "When the enclosing function returns, its local variables are destroyed, so the stored references inside the lambda dangle.",
      "Capture by value (or move ownership with init-captures) whenever a lambda outlives the current stack frame."),
    Q("mcq", "Which `<iterator>` adapter lets `std::copy_if` append into an initially empty `std::vector`?", 0,
      "`std::back_inserter(dest)` creates an output iterator that calls `dest.push_back(...)` for each written element.",
      options=["std::back_inserter", "std::make_unique", "std::prev", "std::distance"]),
])

assignment = L("Assignment: Sales Analytics Pipeline with Algorithms & Lambdas", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- analyze a collection of structured sales records using STL algorithms without hand-written loops,
- use custom lambda predicates, transformations, and reductions cleanly,
- compute filtered totals, top-N rankings, and predicate checks (`std::any_of` / `std::all_of`).

## Design and edge-case notes

Avoid raw `for` loops for filtering, sorting, and summing — express each step with `<algorithm>` and `<numeric>` (`std::copy_if`, `std::sort`, `std::transform`, `std::accumulate`, `std::any_of`). Handle empty filtered subsets safely when computing average revenue so division by zero never occurs.
""", assignment=A(
    "Sales Analytics Pipeline",
    r"""
Given a list of `Sale{std::string region; std::string item; int units; double unit_price;}`, use STL algorithms and lambdas to filter sales for a target region, compute total and average revenue, rank the top 2 transactions by revenue, and check if any single order exceeds 500.00.
""",
    [
        "Define `struct Sale` with a helper method `double revenue() const { return units * unit_price; }`.",
        "Use `std::copy_if` + `std::back_inserter` to extract sales matching region `\"North\"`.",
        "Use `std::sort` with a lambda to sort North sales in descending order of `revenue()` (tie-break by `item` ascending).",
        "Use `std::transform` + `std::accumulate` (with `0.0`) to compute total North revenue and print average revenue.",
        "Use `std::any_of` to check whether any North order has `revenue() > 500.0`.",
    ],
    [("Filtering with copy_if", 20), ("Sorting with tie-break lambda", 25),
     ("Transform and accumulate precision", 25), ("Predicate check with any_of", 15),
     ("Clean output and zero warnings", 15)],
    ["Remember to guard `north.empty()` before dividing by `north.size()`."],
    C("Sales analytics reference solution", r"""
#include <algorithm>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <numeric>
#include <string>
#include <vector>

struct Sale {
    std::string region;
    std::string item;
    int units;
    double unit_price;

    double revenue() const { return units * unit_price; }
};

int main() {
    std::vector<Sale> sales{
        {"North", "Router", 4, 120.00},
        {"South", "Switch", 3, 210.00},
        {"North", "Cable", 15, 12.50},
        {"North", "Firewall", 2, 340.00},
        {"East", "Router", 5, 120.00},
        {"North", "Adapter", 10, 18.75},
    };

    std::vector<Sale> north;
    std::copy_if(sales.begin(), sales.end(), std::back_inserter(north),
                 [](const Sale& s) { return s.region == "North"; });

    std::sort(north.begin(), north.end(), [](const Sale& a, const Sale& b) {
        if (a.revenue() != b.revenue()) return a.revenue() > b.revenue();
        return a.item < b.item;
    });

    std::vector<double> revs;
    std::transform(north.begin(), north.end(), std::back_inserter(revs),
                   [](const Sale& s) { return s.revenue(); });

    double total = std::accumulate(revs.begin(), revs.end(), 0.0);
    double avg = north.empty() ? 0.0 : total / static_cast<double>(north.size());
    bool has_large = std::any_of(north.begin(), north.end(),
                                 [](const Sale& s) { return s.revenue() > 500.0; });

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "North orders: " << north.size() << ", total=" << total << ", avg=" << avg << '\n';
    std::cout << "Top 2 North orders:\n";
    for (std::size_t i = 0; i < std::min<std::size_t>(2, north.size()); ++i) {
        std::cout << "  " << north[i].item << ": " << north[i].revenue() << '\n';
    }
    std::cout << "Any order > 500.00: " << std::boolalpha << has_large << '\n';
}
""", r"""
North orders: 4, total=1535.00, avg=383.75
Top 2 North orders:
  Firewall: 680.00
  Router: 480.00
Any order > 500.00: true
""", "Computes filtered regional analytics cleanly with `copy_if`, `sort`, `transform`, `accumulate`, and `any_of`."),
))

MODULE = M("STL Algorithms and Lambda Expressions",
           "Standard algorithms in <algorithm> and <numeric>, lambda captures, generic lambdas and std::function.",
           [algos, lambdas], [practice], [quiz, assignment])

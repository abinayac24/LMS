## Learning objectives

By the end of this assignment you will be able to:

- analyze a collection of structured sales records using STL algorithms without hand-written loops,
- use custom lambda predicates, transformations, and reductions cleanly,
- compute filtered totals, top-N rankings, and predicate checks (`std::any_of` / `std::all_of`).

## Design and edge-case notes

Avoid raw `for` loops for filtering, sorting, and summing — express each step with `<algorithm>` and `<numeric>` (`std::copy_if`, `std::sort`, `std::transform`, `std::accumulate`, `std::any_of`). Handle empty filtered subsets safely when computing average revenue so division by zero never occurs.

## Assignment: Sales Analytics Pipeline

Given a list of `Sale{std::string region; std::string item; int units; double unit_price;}`, use STL algorithms and lambdas to filter sales for a target region, compute total and average revenue, rank the top 2 transactions by revenue, and check if any single order exceeds 500.00.

### Requirements

1. Define `struct Sale` with a helper method `double revenue() const { return units * unit_price; }`.
2. Use `std::copy_if` + `std::back_inserter` to extract sales matching region `"North"`.
3. Use `std::sort` with a lambda to sort North sales in descending order of `revenue()` (tie-break by `item` ascending).
4. Use `std::transform` + `std::accumulate` (with `0.0`) to compute total North revenue and print average revenue.
5. Use `std::any_of` to check whether any North order has `revenue() > 500.0`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Filtering with copy_if | 20 |
| Sorting with tie-break lambda | 25 |
| Transform and accumulate precision | 25 |
| Predicate check with any_of | 15 |
| Clean output and zero warnings | 15 |

### Hints

- Remember to guard `north.empty()` before dividing by `north.size()`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Sales analytics reference solution

```cpp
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
```

Expected output:

```text
North orders: 4, total=1535.00, avg=383.75
Top 2 North orders:
  Firewall: 680.00
  Router: 480.00
Any order > 500.00: true
```

Computes filtered regional analytics cleanly with `copy_if`, `sort`, `transform`, `accumulate`, and `any_of`.

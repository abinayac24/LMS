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

#### Example: B1/I1/I2/A1 solutions: STL algorithm pipeline

```cpp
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
```

Expected output:

```text
Squared evens: 4 16 36
Unique sorted: 1 2 5 8
Passing count: 3
Top 3 latencies: 310 205 150
```

`std::unique` only shifts unique elements to the front and returns the new logical end, which must be passed to `erase`. `std::partial_sort` places the 3 largest values at `lat[0..2]`.

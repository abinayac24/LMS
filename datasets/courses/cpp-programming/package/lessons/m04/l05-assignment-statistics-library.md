## Learning objectives

By the end of this assignment you will be able to:

- structure a C++ program with forward function declarations (prototypes) above `main` and definitions below,
- pass `std::vector<int>` by `const` reference so helper functions read data without copying,
- implement iterative, standard-algorithm, and recursive functions with explicit base cases,
- use function overloading cleanly across `int` and `double` parameter types.

## Design and edge-case notes

Keep every function free of global state and guard against empty vectors in `mean` and `value_range`. For the recursive `product` function, returning `1` when `from == v.size()` serves as the multiplicative identity base case so the recursion terminates cleanly at the end of the vector.

## Assignment: Statistics functions

Write a small set of functions that analyse a list of integers and call them from `main` on a fixed data set.

### Requirements

1. Implement `int sum(const std::vector<int>&)`, `double mean(...)`, `int range(...)` (max minus min) and `bool contains(..., int)`.
2. Implement a recursive function `long long product(const std::vector<int>&, std::size_t from)` that multiplies elements from an index to the end.
3. Overload `describe` for an `int` (prints parity) and a `double` (prints rounded value).
4. Declare all functions before `main` (prototypes) and define them after it.
5. No global variables; no warnings under `-Wall -Wextra`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct functions | 30 |
| Recursive function with a base case | 20 |
| Overloads | 15 |
| Prototypes and structure | 15 |
| No globals, clean compile, naming | 20 |

### Hints

- Pass the vector by `const&`; Module 6 explains why. For now treat it as 'read-only without copying'.
- The base case of `product` is `from == v.size()`, which returns 1.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Statistics reference solution

```cpp
#include <algorithm>
#include <cmath>
#include <iostream>
#include <vector>

int sum(const std::vector<int>& v);
double mean(const std::vector<int>& v);
int value_range(const std::vector<int>& v);
bool contains(const std::vector<int>& v, int x);
long long product(const std::vector<int>& v, std::size_t from);
void describe(int n);
void describe(double d);

int main() {
    std::vector<int> data{3, 8, 1, 9, 4};
    std::cout << "sum " << sum(data) << ", mean " << mean(data) << ", range " << value_range(data) << '\n';
    std::cout << "contains 9: " << std::boolalpha << contains(data, 9) << ", contains 5: " << contains(data, 5) << '\n';
    std::cout << "product " << product(data, 0) << '\n';
    describe(7);
    describe(3.14159);
}

int sum(const std::vector<int>& v) {
    int total = 0;
    for (int x : v) total += x;
    return total;
}

double mean(const std::vector<int>& v) {
    return v.empty() ? 0.0 : static_cast<double>(sum(v)) / static_cast<double>(v.size());
}

int value_range(const std::vector<int>& v) {
    if (v.empty()) return 0;
    auto [lo, hi] = std::minmax_element(v.begin(), v.end());
    return *hi - *lo;
}

bool contains(const std::vector<int>& v, int x) {
    return std::find(v.begin(), v.end(), x) != v.end();
}

long long product(const std::vector<int>& v, std::size_t from) {
    if (from == v.size()) return 1;
    return v[from] * product(v, from + 1);
}

void describe(int n) { std::cout << n << (n % 2 == 0 ? " is even" : " is odd") << '\n'; }
void describe(double d) { std::cout << "about " << std::lround(d) << '\n'; }
```

Expected output:

```text
sum 25, mean 5, range 8
contains 9: true, contains 5: false
product 864
7 is odd
about 3
```

Prototypes at the top let `main` appear first. `std::minmax_element` returns iterators to the smallest and largest element; the structured binding unpacks the pair (Module 15).

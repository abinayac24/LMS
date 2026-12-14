## Learning objectives

By the end of this assignment you will be able to:

- combine input-controlled loops, accumulators, extremum tracking, and counting in one program,
- write and call a dedicated helper function (`is_prime`) from inside a loop,
- verify ordering across consecutive sequence elements without out-of-bounds access,
- handle empty-input edge cases cleanly before indexing into a container.

## Design and edge-case notes

Read the count `n` first, then read exactly `n` integers into a `std::vector<int>`. If `n <= 0` (empty input), print `no data` and exit early so you never access `v[0]` on an empty vector. Note that negative numbers, `0`, and `1` are never prime, and repeated prime values in the input should all be counted and listed in input order.

## Assignment: Number analyser

Write a program that first reads a count `n` and then `n` integers from standard input and prints a short analysis, then prints a list of the primes among them.

### Requirements

1. Read `n`, then `n` integers (use a loop; do not assume more than 100 values).
2. Print count, sum, minimum, maximum and the number of even values.
3. Print how many values are prime, followed by the primes in input order separated by spaces.
4. Print `Sorted: yes` if the numbers were given in non-decreasing order, otherwise `Sorted: no`.
5. Use a function `bool is_prime(int)`; avoid global variables; compile without warnings under `-Wall -Wextra`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct input loop | 15 |
| Sum, min, max, even count | 25 |
| Prime detection with a function | 25 |
| Sorted check | 15 |
| Clean code, no warnings, clear names | 20 |

### Hints

- Store the values in a `std::vector<int>` (it is introduced fully in Module 5: `push_back` appends).
- For the sorted test compare every value with the previous one and stop at the first decrease.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Number analyser reference solution

```cpp
#include <iostream>
#include <vector>

bool is_prime(int n) {
    if (n < 2) return false;
    for (int d = 2; d * d <= n; ++d) {
        if (n % d == 0) return false;
    }
    return true;
}

int main() {
    int n;
    std::cin >> n;
    std::vector<int> v;
    for (int i = 0; i < n; ++i) {
        int x;
        std::cin >> x;
        v.push_back(x);
    }
    if (v.empty()) {
        std::cout << "no data\n";
        return 0;
    }
    long long sum = 0;
    int lo = v[0], hi = v[0], evens = 0;
    bool sorted = true;
    for (std::size_t i = 0; i < v.size(); ++i) {
        sum += v[i];
        if (v[i] < lo) lo = v[i];
        if (v[i] > hi) hi = v[i];
        if (v[i] % 2 == 0) ++evens;
        if (i > 0 && v[i] < v[i - 1]) sorted = false;
    }
    std::cout << "count " << v.size() << ", sum " << sum << ", min " << lo << ", max " << hi
              << ", evens " << evens << '\n';
    int primes = 0;
    std::vector<int> found;
    for (int x : v) {
        if (is_prime(x)) {
            ++primes;
            found.push_back(x);
        }
    }
    std::cout << primes << " primes:";
    for (int p : found) std::cout << ' ' << p;
    std::cout << '\n';
    std::cout << "Sorted: " << (sorted ? "yes" : "no") << '\n';
}
```

Input used for this run:

```text
8
9 2 15 7 7 20 1 13
```

Expected output:

```text
count 8, sum 74, min 1, max 20, evens 2
4 primes: 2 7 7 13
Sorted: no
```

Input `8` values `9 2 15 7 7 20 1 13`: the numbers are not sorted (15 is followed by 7). The primes are 2, 7, 7 and 13.

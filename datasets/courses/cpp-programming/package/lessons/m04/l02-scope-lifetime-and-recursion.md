## Learning objectives

By the end of this lesson you will be able to:

- explain block scope, global scope and the lifetime of local variables,
- use `static` locals and `const` globals correctly,
- write recursive functions with a base case and a recursive step,
- compare recursion with iteration and recognise stack-overflow risk.

## Scope and lifetime

A name declared inside a block `{ }` is visible only from its declaration to the end of the block. Locals are created when execution reaches them and destroyed when the block ends. A name in an inner block **shadows** one of the same name in an outer block; avoid it, it hides bugs (`-Wshadow` warns).

**Globals** live for the whole program and are visible everywhere. They make code hard to test and reason about; prefer parameters and return values. `const`/`constexpr` globals are fine.

A **`static` local** keeps its value between calls: it is initialised once, the first time execution reaches it.

## Recursion

A recursive function calls itself on a smaller problem. It needs:

1. a **base case** that returns without recursing, and
2. a **recursive step** that moves towards the base case.

Factorial: `n! = n * (n-1)!` with `0! = 1`. Each call waits on the stack for the smaller call to return. Without a reachable base case the stack grows until the program crashes (**stack overflow**).

## Recursion or iteration?

Any recursion can be rewritten as a loop. Recursion is clearest for naturally recursive structures (trees, divide-and-conquer, backtracking). A loop is cheaper for simple repetition because it avoids call overhead and deep stacks. Naive recursion can also be very slow: `fib(n)` calling `fib(n-1)` and `fib(n-2)` recomputes the same values exponentially often. Remembering results (**memoisation**) fixes that.

#### Example: Scope, shadowing and static locals

```cpp
#include <iostream>

int counter() {
    static int calls = 0;     // initialised once, kept between calls
    return ++calls;
}

int main() {
    int x = 10;
    {
        int x = 20;           // shadows the outer x inside this block
        std::cout << "inner x = " << x << '\n';
    }
    std::cout << "outer x = " << x << '\n';
    std::cout << counter() << counter() << counter() << '\n';
}
```

Expected output:

```text
inner x = 20
outer x = 10
123
```

The inner `x` is a different variable that disappears at the closing brace. `calls` survives between the three calls, so the output is 1, 2, 3 written without separators.

#### Example: Recursion: factorial, power and digit sum

```cpp
#include <iostream>

long long factorial(int n) {
    if (n <= 1) return 1;                 // base case
    return n * factorial(n - 1);          // recursive step
}

long long power(long long base, int exp) {
    if (exp == 0) return 1;
    long long half = power(base, exp / 2);
    return exp % 2 == 0 ? half * half : half * half * base;
}

int digit_sum(int n) {
    return n < 10 ? n : n % 10 + digit_sum(n / 10);
}

int main() {
    std::cout << "10! = " << factorial(10) << '\n';
    std::cout << "2^30 = " << power(2, 30) << '\n';
    std::cout << "digit_sum(90417) = " << digit_sum(90417) << '\n';
}
```

Expected output:

```text
10! = 3628800
2^30 = 1073741824
digit_sum(90417) = 21
```

`power` halves the exponent each time (about log2(exp) calls instead of exp), a first taste of divide and conquer. Every function has a base case that stops the recursion.

#### Example: Fibonacci: naive recursion versus memoisation

```cpp
#include <iostream>
#include <vector>

long long calls_naive = 0;

long long fib_naive(int n) {
    ++calls_naive;
    return n < 2 ? n : fib_naive(n - 1) + fib_naive(n - 2);
}

long long fib_memo(int n, std::vector<long long>& memo) {
    if (n < 2) return n;
    if (memo[n] != -1) return memo[n];
    return memo[n] = fib_memo(n - 1, memo) + fib_memo(n - 2, memo);
}

int main() {
    std::cout << "fib(25) naive = " << fib_naive(25) << " using " << calls_naive << " calls\n";
    std::vector<long long> memo(91, -1);
    std::cout << "fib(90) memo  = " << fib_memo(90, memo) << '\n';
}
```

Expected output:

```text
fib(25) naive = 75025 using 242785 calls
fib(90) memo  = 2880067194370816120
```

The naive version makes 242785 calls for `fib(25)`; computing `fib(90)` that way would take longer than a human lifetime. The memo vector stores each result once. The `std::vector<long long>&` parameter is a reference (Module 6) so all calls share one table.

#### Example: Recursion: binary search and Euclid

```cpp
#include <iostream>
#include <vector>

int binary_search(const std::vector<int>& v, int target, int lo, int hi) {
    if (lo > hi) return -1;
    int mid = lo + (hi - lo) / 2;
    if (v[mid] == target) return mid;
    return v[mid] < target ? binary_search(v, target, mid + 1, hi) : binary_search(v, target, lo, mid - 1);
}

int gcd(int a, int b) { return b == 0 ? a : gcd(b, a % b); }

int main() {
    std::vector<int> sorted{2, 5, 8, 12, 16, 23, 38, 56, 72, 91};
    std::cout << binary_search(sorted, 23, 0, static_cast<int>(sorted.size()) - 1) << ' '
              << binary_search(sorted, 7, 0, static_cast<int>(sorted.size()) - 1) << '\n';
    std::cout << gcd(1071, 462) << '\n';
}
```

Expected output:

```text
5 -1
21
```

Binary search discards half of the remaining range per call; it returns the index (5) or -1 when the target is absent. The recursive gcd is Euclid's algorithm written as a one-liner.

## Common mistakes

- Missing or unreachable base case, which ends in a stack overflow.
- Recursing on a problem that does not get smaller (`f(n)` calls `f(n)`).
- Integer overflow in `factorial` for `n > 20` with `long long`.
- Using a global variable as hidden shared state between calls.
- Returning a reference or pointer to a local variable (it is destroyed when the function returns).

from h import L, C, Q, A, M
from links import links

basics = L("Functions: Declaring, Calling and Returning", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- declare and define functions with parameters and return values,
- separate a declaration (prototype) from its definition,
- explain pass-by-value and why a function cannot change the caller's variable,
- use default arguments and function overloading,
- write `inline`, `constexpr` and `[[nodiscard]]` functions where they help.

## Why functions

A function gives a name to a piece of logic so you can reuse, test and understand it separately. A good function does one thing, has a name that says what it does and keeps its parameter list short.

```cpp
double average(double a, double b) {   // return type, name, parameters
    return (a + b) / 2;
}
```

A function that returns nothing has the return type `void`. `main` is special: it returns `int` and reaching its end implies `return 0;`.

## Declaration and definition

C++ reads a file from top to bottom, so a function must be **declared** before its first use. A declaration (prototype) states the signature; the definition provides the body and may come later:

```cpp
int square(int x);            // declaration
int main() { return square(4); }
int square(int x) { return x * x; }   // definition
```

In larger programs declarations live in header files (Module 16 shows the multi-file layout).

## Pass by value

Arguments are **copied** into the parameters. Changing a parameter inside the function does not change the caller's variable. Passing by reference (next module) is the alternative when the function must modify the original or when a copy would be expensive.

## Default arguments

`void greet(std::string name, std::string greeting = "Hello")` can be called as `greet("Ana")`. Defaults are given once, in the declaration, and only for the rightmost parameters.

## Overloading

Several functions may share a name if their parameter lists differ. The compiler chooses the best match from the argument types:

```cpp
int    max_of(int a, int b);
double max_of(double a, double b);
```

The return type alone cannot distinguish overloads.

## Useful specifiers

- `constexpr` allows evaluation at compile time when the arguments are constants.
- `inline` is a linker instruction (many definitions allowed, needed for header-defined functions) rather than a speed command.
- `[[nodiscard]]` makes the compiler warn when a caller ignores the returned value, helpful for error codes and pure computations.
""", code=[
    C("Functions with parameters, return values and void", r"""
#include <iostream>
#include <string>

double average(double a, double b) { return (a + b) / 2; }

bool is_leap_year(int year) {
    return (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
}

void print_banner(const std::string& title) {
    std::cout << "== " << title << " ==\n";
}

int main() {
    print_banner("Results");
    std::cout << "average(7, 10) = " << average(7, 10) << '\n';
    for (int y : {1900, 2000, 2024, 2025}) {
        std::cout << y << (is_leap_year(y) ? " is" : " is not") << " a leap year\n";
    }
}
""", r"""
== Results ==
average(7, 10) = 8.5
1900 is not a leap year
2000 is a leap year
2024 is a leap year
2025 is not a leap year
""", "`average` returns a `double`; `is_leap_year` returns a `bool` used directly in a conditional expression; `print_banner` returns nothing. The leap-year rule: divisible by 4, except centuries, unless divisible by 400."),
    C("Pass by value does not change the caller", r"""
#include <iostream>

void try_to_change(int n) {
    n = 99;
    std::cout << "inside: " << n << '\n';
}

int main() {
    int value = 5;
    try_to_change(value);
    std::cout << "outside: " << value << '\n';
}
""", r"""
inside: 99
outside: 5
""", "The function worked on a copy. To modify the caller's variable you need a reference parameter, which Module 6 introduces."),
    C("Default arguments and overloading", r"""
#include <iostream>
#include <string>

std::string greet(const std::string& name, const std::string& greeting = "Hello") {
    return greeting + ", " + name + "!";
}

int max_of(int a, int b) { return a > b ? a : b; }
double max_of(double a, double b) { return a > b ? a : b; }
std::string max_of(const std::string& a, const std::string& b) { return a > b ? a : b; }

int main() {
    std::cout << greet("Ana") << '\n';
    std::cout << greet("Ben", "Good morning") << '\n';
    std::cout << max_of(3, 8) << ' ' << max_of(2.5, 1.5) << ' ' << max_of(std::string("pear"), std::string("apple")) << '\n';
}
""", r"""
Hello, Ana!
Good morning, Ben!
8 2.5 pear
""", "The compiler selects the overload from the argument types: `int`, `double` and `std::string`. A literal such as `\"pear\"` would be a `const char*`, which is why the example wraps it in `std::string`."),
    C("constexpr and [[nodiscard]]", r"""
#include <iostream>

constexpr int square(int x) { return x * x; }

[[nodiscard]] bool in_range(int value, int lo, int hi) { return value >= lo && value <= hi; }

int main() {
    constexpr int area = square(12);       // computed by the compiler
    static_assert(area == 144, "square is broken");
    std::cout << area << '\n';
    if (in_range(7, 1, 10)) std::cout << "7 is in range\n";
    // in_range(7, 1, 10);  // warning: ignoring return value of a [[nodiscard]] function
}
""", r"""
144
7 is in range
""", "`static_assert` proves at compile time that `square(12)` equals 144. The commented call would trigger a warning because the result is discarded."),
], after=r"""
## Common mistakes

- Calling a function before it is declared.
- Expecting a parameter change to affect the caller (pass by value).
- Forgetting `return` in a non-void function: undefined behaviour if the end is reached.
- Ambiguous overloads such as `f(int)` and `f(long)` called with `f(3.5)`; the compiler may refuse to guess.
- Putting default arguments in both the declaration and the definition.
""", links=links("functions", "overload", "defargs", "v:fcc"))

scope = L("Scope, Lifetime and Recursion", 45, r"""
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
""", code=[
    C("Scope, shadowing and static locals", r"""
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
""", r"""
inner x = 20
outer x = 10
123
""", "The inner `x` is a different variable that disappears at the closing brace. `calls` survives between the three calls, so the output is 1, 2, 3 written without separators."),
    C("Recursion: factorial, power and digit sum", r"""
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
""", r"""
10! = 3628800
2^30 = 1073741824
digit_sum(90417) = 21
""", "`power` halves the exponent each time (about log2(exp) calls instead of exp), a first taste of divide and conquer. Every function has a base case that stops the recursion."),
    C("Fibonacci: naive recursion versus memoisation", r"""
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
""", r"""
fib(25) naive = 75025 using 242785 calls
fib(90) memo  = 2880067194370816120
""", "The naive version makes 242785 calls for `fib(25)`; computing `fib(90)` that way would take longer than a human lifetime. The memo vector stores each result once. The `std::vector<long long>&` parameter is a reference (Module 6) so all calls share one table."),
    C("Recursion: binary search and Euclid", r"""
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
""", r"""
5 -1
21
""", "Binary search discards half of the remaining range per call; it returns the index (5) or -1 when the target is absent. The recursive gcd is Euclid's algorithm written as a one-liner."),
], after=r"""
## Common mistakes

- Missing or unreachable base case, which ends in a stack overflow.
- Recursing on a problem that does not get smaller (`f(n)` calls `f(n)`).
- Integer overflow in `factorial` for `n > 20` with `long long`.
- Using a global variable as hidden shared state between calls.
- Returning a reference or pointer to a local variable (it is destroyed when the function returns).
""", links=links("functions", "v:bro"))

practice = L("Practice: Function Exercises", 60, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write small single-purpose functions and test them across multiple inputs,
- implement both iterative and recursive solutions and compare their base cases,
- trace recursive backtracking on small combinatorial inputs and spot missing base cases.

## Beginner

**B1.** Write `bool is_even(int)` and use it to print the even numbers between 1 and 10.

**B2.** Write `int max3(int a, int b, int c)` and test it with three different orderings of the same numbers.

## Intermediate

**I1.** Write a function that returns the number of digits of a positive integer, once with a loop and once recursively.

**I2.** Implement `bool is_palindrome(int n)` that tests whether a number reads the same in both directions (121 and 1331 yes, 123 no).

## Advanced

**A1.** Write a recursive function that prints all permutations of the characters `abc`. *Hint: swap the current position with each later position, recurse, swap back.*

## Debugging exercise

```cpp
int factorial(int n) {
    return n * factorial(n - 1);
}
```

**What is wrong?** There is no base case, so the recursion never stops and the program crashes with a stack overflow. Add `if (n <= 1) return 1;`.

## Real-world scenario: loan instalment

A bank computes a monthly instalment with `emi = P * r * (1+r)^n / ((1+r)^n - 1)` where `P` is the amount, `r` the monthly rate and `n` the number of months. Break the computation into small functions instead of one long expression.
""", code=[
    C("B1/B2 solution", r"""
#include <iostream>

bool is_even(int n) { return n % 2 == 0; }

int max3(int a, int b, int c) {
    int m = a;
    if (b > m) m = b;
    if (c > m) m = c;
    return m;
}

int main() {
    for (int i = 1; i <= 10; ++i) {
        if (is_even(i)) std::cout << i << ' ';
    }
    std::cout << '\n' << max3(3, 9, 5) << ' ' << max3(9, 3, 5) << ' ' << max3(5, 3, 9) << '\n';
}
""", r"""
2 4 6 8 10 
9 9 9
""", "Every ordering of the same three numbers gives 9, which is what a test of `max3` should demonstrate."),
    C("I1/I2 solution: digits and palindromes", r"""
#include <iostream>

int digits_loop(int n) {
    int count = 1;
    while (n >= 10) {
        n /= 10;
        ++count;
    }
    return count;
}

int digits_rec(int n) { return n < 10 ? 1 : 1 + digits_rec(n / 10); }

bool is_palindrome(int n) {
    int original = n, reversed = 0;
    while (n > 0) {
        reversed = reversed * 10 + n % 10;
        n /= 10;
    }
    return original == reversed;
}

int main() {
    std::cout << digits_loop(90417) << ' ' << digits_rec(90417) << ' ' << digits_rec(7) << '\n';
    for (int n : {121, 1331, 123, 10}) {
        std::cout << n << (is_palindrome(n) ? " palindrome" : " not a palindrome") << '\n';
    }
}
""", r"""
5 5 1
121 palindrome
1331 palindrome
123 not a palindrome
10 not a palindrome
""", "10 reverses to 1, so it is not a palindrome. Both digit counters agree."),
    C("A1 solution: permutations by backtracking", r"""
#include <iostream>
#include <string>
#include <utility>

void permute(std::string& s, std::size_t start) {
    if (start == s.size()) {
        std::cout << s << ' ';
        return;
    }
    for (std::size_t i = start; i < s.size(); ++i) {
        std::swap(s[start], s[i]);
        permute(s, start + 1);
        std::swap(s[start], s[i]);   // undo (backtrack)
    }
}

int main() {
    std::string s = "abc";
    permute(s, 0);
    std::cout << '\n';
}
""", r"""
abc acb bac bca cba cab 
""", "Each call fixes one position and recurses on the rest; swapping back restores the string so the next iteration starts from the same state. Three characters give 3! = 6 permutations."),
    C("Scenario solution: loan instalment in small functions", r"""
#include <cmath>
#include <iomanip>
#include <iostream>

double monthly_rate(double annual_percent) { return annual_percent / 12.0 / 100.0; }

double emi(double principal, double annual_percent, int months) {
    double r = monthly_rate(annual_percent);
    double growth = std::pow(1.0 + r, months);
    return principal * r * growth / (growth - 1.0);
}

int main() {
    std::cout << std::fixed << std::setprecision(2);
    double m = emi(500000, 9.0, 60);
    std::cout << "EMI: " << m << '\n';
    std::cout << "Total paid: " << m * 60 << '\n';
    std::cout << "Interest: " << m * 60 - 500000 << '\n';
}
""", r"""
EMI: 10379.18
Total paid: 622750.66
Interest: 122750.66
""", "Splitting the formula into `monthly_rate` and `emi` makes each part testable. `std::pow` comes from `<cmath>`."),
])

quiz = L("Quiz: Functions and Recursion", 20, r"""
## Learning objectives

- Check your understanding of functions, scope and recursion.
""", quiz=[
    Q("mcq", "What happens to the caller's variable when a function changes its by-value parameter?", 0,
      "The parameter is a copy; the original is unchanged.",
      options=["Nothing, it stays the same", "It changes too", "Compile error", "It becomes zero"]),
    Q("truefalse", "Two overloads may differ only in their return type.", False,
      "Overload resolution looks at the arguments, not at what the result is assigned to."),
    Q("output", "What does this print?", "123",
      "The static local keeps its value between calls: 1, 2, 3.",
      code="int next() { static int n = 0; return ++n; }\nint main() { std::cout << next() << next() << next(); }"),
    Q("mcq", "What is the essential part missing in a recursion that overflows the stack?", 2,
      "Without a reachable base case the calls never stop.",
      options=["A loop", "A pointer", "A base case", "A global variable"]),
    Q("fill", "Complete the default argument: `void log(std::string msg, int level ___ 1);`", "=",
      "A default value is written `int level = 1`."),
    Q("multi", "Which statements about `constexpr` functions are true?", [0, 2],
      "They can be evaluated at compile time with constant arguments and may still be called at run time with ordinary values.",
      options=["They can be evaluated at compile time", "They must be recursive", "They can also run at run time", "They cannot take parameters"]),
    Q("debug", "Why is this function dangerous?", "It returns a reference to a local variable that is destroyed when the function returns.",
      "Using such a reference is undefined behaviour. Return by value instead.",
      code="int& make() {\n    int x = 42;\n    return x;\n}"),
    Q("short", "Why is naive recursive Fibonacci slow and how do you fix it?", "It recomputes the same sub-results exponentially often; store results (memoisation) or iterate.",
      "fib(n) calls fib(n-1) and fib(n-2), which overlap heavily."),
    Q("mcq", "`int f(int a, int b = 2, int c);` is...", 1,
      "Default arguments must be the rightmost parameters, so a non-default parameter cannot follow one with a default.",
      options=["valid", "invalid", "valid only in C", "valid with inline"]),
])

assignment = L("Assignment: Statistics Library", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- structure a C++ program with forward function declarations (prototypes) above `main` and definitions below,
- pass `std::vector<int>` by `const` reference so helper functions read data without copying,
- implement iterative, standard-algorithm, and recursive functions with explicit base cases,
- use function overloading cleanly across `int` and `double` parameter types.

## Design and edge-case notes

Keep every function free of global state and guard against empty vectors in `mean` and `value_range`. For the recursive `product` function, returning `1` when `from == v.size()` serves as the multiplicative identity base case so the recursion terminates cleanly at the end of the vector.
""", assignment=A(
    "Statistics functions",
    r"""
Write a small set of functions that analyse a list of integers and call them from `main` on a fixed data set.
""",
    [
        "Implement `int sum(const std::vector<int>&)`, `double mean(...)`, `int range(...)` (max minus min) and `bool contains(..., int)`.",
        "Implement a recursive function `long long product(const std::vector<int>&, std::size_t from)` that multiplies elements from an index to the end.",
        "Overload `describe` for an `int` (prints parity) and a `double` (prints rounded value).",
        "Declare all functions before `main` (prototypes) and define them after it.",
        "No global variables; no warnings under `-Wall -Wextra`.",
    ],
    [("Correct functions", 30), ("Recursive function with a base case", 20), ("Overloads", 15),
     ("Prototypes and structure", 15), ("No globals, clean compile, naming", 20)],
    ["Pass the vector by `const&`; Module 6 explains why. For now treat it as 'read-only without copying'.",
     "The base case of `product` is `from == v.size()`, which returns 1."],
    C("Statistics reference solution", r"""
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
""", r"""
sum 25, mean 5, range 8
contains 9: true, contains 5: false
product 864
7 is odd
about 3
""", "Prototypes at the top let `main` appear first. `std::minmax_element` returns iterators to the smallest and largest element; the structured binding unpacks the pair (Module 15)."),
))

MODULE = M("Functions, Scope and Recursion",
           "Declaring and calling functions, parameters, overloading, scope and lifetime, recursion, memoisation and designing with small functions.",
           [basics, scope], [practice], [quiz, assignment])

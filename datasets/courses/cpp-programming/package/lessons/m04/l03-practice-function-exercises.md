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

#### Example: B1/B2 solution

```cpp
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
```

Expected output:

```text
2 4 6 8 10 
9 9 9
```

Every ordering of the same three numbers gives 9, which is what a test of `max3` should demonstrate.

#### Example: I1/I2 solution: digits and palindromes

```cpp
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
```

Expected output:

```text
5 5 1
121 palindrome
1331 palindrome
123 not a palindrome
10 not a palindrome
```

10 reverses to 1, so it is not a palindrome. Both digit counters agree.

#### Example: A1 solution: permutations by backtracking

```cpp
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
```

Expected output:

```text
abc acb bac bca cba cab 
```

Each call fixes one position and recurses on the rest; swapping back restores the string so the next iteration starts from the same state. Three characters give 3! = 6 permutations.

#### Example: Scenario solution: loan instalment in small functions

```cpp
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
```

Expected output:

```text
EMI: 10379.18
Total paid: 622750.66
Interest: 122750.66
```

Splitting the formula into `monthly_rate` and `emi` makes each part testable. `std::pow` comes from `<cmath>`.

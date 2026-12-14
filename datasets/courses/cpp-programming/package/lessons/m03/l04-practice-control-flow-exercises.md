## Learning objectives

By the end of this practice lesson you will be able to:

- translate real-world rules and tiered tariffs into `if`/`else if`/`else` chains,
- use `while` and `for` loops for digit extraction, Euclid's GCD, and sequence generation,
- diagnose classic control-flow mistakes such as stray semicolons after loop headers.

## How to use this lesson

Write each program yourself and compile it before looking at the solution or hint. Every exercise has an expected result so you can check your own output.

## Beginner

**B1. Even or odd.** Read an integer and print whether it is even or odd (also handle negatives).

**B2. Sum of digits.** Read a positive integer and print the sum of its decimal digits. *Hint: `n % 10` gives the last digit, `n /= 10` removes it.*

## Intermediate

**I1. FizzBuzz.** Print the numbers 1 to 15; multiples of 3 become `Fizz`, multiples of 5 `Buzz`, multiples of both `FizzBuzz`.

**I2. Greatest common divisor.** Implement Euclid's algorithm with a `while` loop: replace `(a, b)` by `(b, a % b)` until `b` is zero.

## Advanced

**A1. Number guessing logic.** Given a secret number and a list of guesses, print `low`, `high` or `correct` for every guess and stop at the first correct one, reporting the number of attempts.

## Debugging exercise

The program below should print the numbers from 1 to 5 and their sum (15). It prints something else. Find the bug before reading the fix.

```cpp
int sum = 0;
for (int i = 1; i <= 5; i++);
{
    std::cout << i << ' ';
    sum += i;
}
std::cout << "sum " << sum;
```

**What is wrong?** The semicolon after the `for (...)` header is an empty loop body. The braces are a separate block that runs once, after the loop, where `i` no longer exists (compile error). Remove the semicolon.

## Real-world scenario: electricity bill

A utility charges 4.00 per unit for the first 100 units, 6.00 for the next 100 units and 8.50 for every unit above 200. Calculate the bill for a customer's consumption. This is a tiered tariff, a standard use of `if` chains.

#### Example: B2 solution: sum of digits

```cpp
#include <iostream>

int main() {
    int n;
    std::cin >> n;
    int sum = 0;
    while (n > 0) {
        sum += n % 10;
        n /= 10;
    }
    std::cout << sum << '\n';
}
```

Input used for this run:

```text
90417
```

Expected output:

```text
21
```

For 90417: 7+1+4+0+9 = 21.

#### Example: I1 solution: FizzBuzz

```cpp
#include <iostream>

int main() {
    for (int i = 1; i <= 15; ++i) {
        if (i % 15 == 0)      std::cout << "FizzBuzz";
        else if (i % 3 == 0)  std::cout << "Fizz";
        else if (i % 5 == 0)  std::cout << "Buzz";
        else                  std::cout << i;
        std::cout << (i < 15 ? " " : "\n");
    }
}
```

Expected output:

```text
1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
```

The combined test must come first, otherwise 15 would print only `Fizz`.

#### Example: I2 solution: Euclid's algorithm

```cpp
#include <iostream>

int gcd(int a, int b) {
    while (b != 0) {
        int r = a % b;
        a = b;
        b = r;
    }
    return a;
}

int main() {
    std::cout << gcd(84, 36) << ' ' << gcd(17, 5) << ' ' << gcd(0, 9) << '\n';
}
```

Expected output:

```text
12 1 9
```

84,36 -> 36,12 -> 12,0 so the result is 12. Coprime numbers give 1. `gcd(0, 9)` swaps once and returns 9.

#### Example: A1 solution: guessing feedback

```cpp
#include <iostream>
#include <vector>

int main() {
    const int secret = 42;
    std::vector<int> guesses{50, 25, 40, 42, 7};
    int attempts = 0;
    for (int g : guesses) {
        ++attempts;
        if (g == secret) {
            std::cout << g << ": correct\n";
            break;
        }
        std::cout << g << ": " << (g > secret ? "high" : "low") << '\n';
    }
    std::cout << "attempts: " << attempts << '\n';
}
```

Expected output:

```text
50: high
25: low
40: low
42: correct
attempts: 4
```

The final guess (7) is never processed because `break` leaves the loop on the correct one.

#### Example: Scenario solution: tiered electricity bill

```cpp
#include <iomanip>
#include <iostream>

double bill(int units) {
    double total = 0.0;
    if (units > 200) {
        total += (units - 200) * 8.50;
        units = 200;
    }
    if (units > 100) {
        total += (units - 100) * 6.00;
        units = 100;
    }
    total += units * 4.00;
    return total;
}

int main() {
    std::cout << std::fixed << std::setprecision(2);
    for (int u : {80, 100, 150, 260}) {
        std::cout << std::setw(4) << u << " units: " << std::setw(8) << bill(u) << '\n';
    }
}
```

Expected output:

```text
  80 units:   320.00
 100 units:   400.00
 150 units:   700.00
 260 units:  1510.00
```

The bill is computed from the top tier downwards, peeling off the units that belong to each tier. 260 units = 60 x 8.50 + 100 x 6.00 + 100 x 4.00.

from h import L, C, Q, A, M
from links import links

branching = L("Decisions: if, else and switch", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose between code paths with `if`, `else if` and `else`,
- combine conditions with `&&`, `||` and `!` and know when evaluation stops early,
- use `switch` for selection on integers, characters and enumerations,
- use the `if` initialiser (C++17) to keep helper variables local.

## The if statement

A program becomes useful when it reacts to data. `if` runs a block only when a condition is true:

```cpp
if (temperature > 30) {
    std::cout << "hot\n";
} else if (temperature > 15) {
    std::cout << "mild\n";
} else {
    std::cout << "cold\n";
}
```

The condition is converted to `bool`: zero is false, everything else is true. Always write the braces, even for a single statement. Code without braces is the classic source of the "goto fail" class of bugs, where a second indented line is not actually part of the `if`.

## Combining conditions

| Operator | Meaning | Stops early? |
|---|---|---|
| `a && b` | both true | if `a` is false, `b` is not evaluated |
| `a \|\| b` | at least one true | if `a` is true, `b` is not evaluated |
| `!a` | negation | no |

Early stopping (**short-circuit evaluation**) lets you guard a risky test: `index < size && values[index] > 0` never reads outside the container because the second operand is skipped when the first is false.

## The switch statement

`switch` compares one integer-like value against constant labels:

```cpp
switch (grade) {
    case 'A': std::cout << "excellent\n"; break;
    case 'B':
    case 'C': std::cout << "good\n"; break;
    default:  std::cout << "unknown\n";
}
```

Without `break` execution **falls through** into the next label. That is occasionally useful (the `'B'`/`'C'` pair above) but usually a bug; since C++17 the attribute `[[fallthrough]];` documents an intentional fall-through and silences compiler warnings. Add a `default` label so unexpected values are handled.

## if with an initialiser

C++17 lets you declare a variable in the `if` header. Its scope is the whole if/else chain and nothing else:

```cpp
if (auto pos = text.find('@'); pos != std::string::npos) {
    std::cout << "at index " << pos << '\n';
}
```
""", code=[
    C("Ticket price with if / else if", r"""
#include <iostream>

int main() {
    int ages[] = {4, 12, 35, 70};
    for (int age : ages) {
        double price;
        if (age < 5) {
            price = 0.0;
        } else if (age <= 17) {
            price = 6.5;
        } else if (age >= 65) {
            price = 7.0;
        } else {
            price = 12.0;
        }
        std::cout << "Age " << age << " pays " << price << '\n';
    }
}
""", r"""
Age 4 pays 0
Age 12 pays 6.5
Age 35 pays 12
Age 70 pays 7
""", "The chain is evaluated top to bottom and the first true condition wins, so the order of the tests matters: an age of 4 never reaches the later branches. `price` is assigned in every branch, so it is never read uninitialised."),
    C("switch with fall-through and default", r"""
#include <iostream>

int days_in(int month, bool leap) {
    switch (month) {
        case 2:
            return leap ? 29 : 28;
        case 4:
        case 6:
        case 9:
        case 11:
            return 30;
        case 1: case 3: case 5: case 7: case 8: case 10: case 12:
            return 31;
        default:
            return -1;
    }
}

int main() {
    std::cout << days_in(2, false) << ' ' << days_in(2, true) << ' ' << days_in(6, false)
              << ' ' << days_in(12, false) << ' ' << days_in(13, false) << '\n';
}
""", r"""
28 29 30 31 -1
""", "Several labels share one result by stacking them. `return` leaves the function so no `break` is needed. Month 13 reaches `default`, which reports `-1` to signal an invalid month."),
    C("Short-circuit evaluation guards a risky test", r"""
#include <iostream>
#include <vector>

bool first_is_positive(const std::vector<int>& v) {
    return !v.empty() && v[0] > 0;   // v[0] is only read when the vector is not empty
}

int main() {
    std::cout << std::boolalpha;
    std::cout << first_is_positive({}) << ' ' << first_is_positive({5}) << ' ' << first_is_positive({-1}) << '\n';
}
""", r"""
false true false
""", "For the empty vector `!v.empty()` is false, so `v[0]` is never evaluated. Without the guard that read would be undefined behaviour. `std::boolalpha` prints `true`/`false` instead of 1/0."),
    C("if with an initialiser", r"""
#include <iostream>
#include <string>

int main() {
    for (std::string email : {"maya@example.com", "invalid-address"}) {
        if (auto at = email.find('@'); at != std::string::npos) {
            std::cout << email.substr(0, at) << " at " << email.substr(at + 1) << '\n';
        } else {
            std::cout << email << " has no @ (find returned npos)\n";
        }
    }
}
""", r"""
maya at example.com
invalid-address has no @ (find returned npos)
""", "`at` exists only inside the if/else chain. `std::string::npos` is the special \"not found\" value returned by `find`."),
], after=r"""
## Common mistakes

- **`=` instead of `==`.** `if (x = 5)` assigns 5 and is always true. Compile with `-Wall`, which warns about it.
- **Missing `break`** in a `switch`, so the next case also runs.
- **Wrong order of overlapping tests**, such as testing `age >= 18` before `age >= 65` and never reaching the second.
- **Floating-point equality.** `0.1 + 0.2 == 0.3` is false; compare with a tolerance.
- **Declaring a variable directly in a `case`** without braces: jumping over its initialisation does not compile. Wrap the case body in `{ }`.
""", links=links("if", "switch", "v:fcc"))

loops = L("Repetition: while, do-while and for", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- pick the right loop for a task: `while`, `do ... while`, `for` or range-based `for`,
- write loop conditions that terminate and avoid off-by-one errors,
- use `break` and `continue` deliberately,
- nest loops to work with tables.

## Choosing a loop

| Loop | Use it when | Condition tested |
|---|---|---|
| `while (cond)` | the number of repeats is not known up front | before each pass |
| `do { } while (cond);` | the body must run at least once (menus, input validation) | after each pass |
| `for (init; cond; step)` | you count or step through a range | before each pass |
| `for (auto x : range)` | you visit every element of a container | built in |

## while and do-while

```cpp
int n = 27, steps = 0;
while (n != 1) {
    n = (n % 2 == 0) ? n / 2 : 3 * n + 1;
    ++steps;
}
```

The body of a `do ... while` always runs once. Note the semicolon after the closing parenthesis.

## The counting for loop

`for (int i = 0; i < 5; ++i)` runs with `i` = 0, 1, 2, 3, 4. The usual convention is to start at 0 and use `<` with the number of elements; `<=` with a size is the standard off-by-one bug that reads one element too many. The loop variable lives only inside the loop.

## Range-based for

`for (const auto& item : items)` visits each element without index arithmetic. Use `const auto&` to avoid copying large elements and `auto&` when you need to modify them.

## break and continue

`break` leaves the innermost loop at once. `continue` skips the rest of the current pass and starts the next one. Both are fine for clear "stop when found" or "skip invalid input" logic; overusing them makes loops hard to follow.

## Nested loops

The inner loop runs completely for every pass of the outer loop. With `n` outer and `m` inner passes the body runs `n * m` times, which is why deeply nested loops become slow.
""", code=[
    C("Collatz sequence with while", r"""
#include <iostream>

int main() {
    int n = 27;
    int steps = 0;
    int peak = n;
    while (n != 1) {
        n = (n % 2 == 0) ? n / 2 : 3 * n + 1;
        ++steps;
        if (n > peak) peak = n;
    }
    std::cout << "27 reaches 1 after " << steps << " steps, peak " << peak << '\n';
}
""", r"""
27 reaches 1 after 111 steps, peak 9232
""", "The loop count is not known in advance, which is why `while` fits. Each pass either halves an even number or applies `3n+1` to an odd one."),
    C("do-while: validate input at least once", r"""
#include <iostream>

int main() {
    int value;
    do {
        std::cout << "Enter a number from 1 to 10: ";
        std::cin >> value;
    } while (value < 1 || value > 10);
    std::cout << "\nAccepted " << value << '\n';
}
""", r"""
Enter a number from 1 to 10: Enter a number from 1 to 10: Enter a number from 1 to 10: 
Accepted 7
""", "The program asks again until the number is inside the range. The input file supplies 0, 42 and then 7; the prompt is printed three times because the body ran three times.", stdin="0\n42\n7\n"),
    C("for, range-for, break and continue", r"""
#include <iostream>
#include <vector>

int main() {
    std::vector<int> data{4, -2, 9, 0, 15, 7};

    int sum = 0;
    for (int i = 0; i < static_cast<int>(data.size()); ++i) {
        if (data[i] < 0) continue;        // skip negatives
        if (data[i] == 0) break;          // a zero ends the data
        sum += data[i];
    }
    std::cout << "sum before the zero (negatives skipped): " << sum << '\n';

    int total = 0;
    for (const auto& x : data) total += x;
    std::cout << "sum of everything: " << total << '\n';
}
""", r"""
sum before the zero (negatives skipped): 13
sum of everything: 33
""", "`continue` jumps straight to `++i`; `break` leaves the loop on the zero, so 15 and 7 are never added. The range-for in the second part visits every element: 4-2+9+0+15+7."),
    C("Nested loops: multiplication table", r"""
#include <iomanip>
#include <iostream>

int main() {
    for (int row = 1; row <= 4; ++row) {
        for (int col = 1; col <= 5; ++col) {
            std::cout << std::setw(4) << row * col;
        }
        std::cout << '\n';
    }
}
""", r"""
   1   2   3   4   5
   2   4   6   8  10
   3   6   9  12  15
   4   8  12  16  20
""", "The outer loop produces rows, the inner loop columns; the newline after the inner loop ends each row. `std::setw(4)` right-aligns every number in a field of width 4."),
], after=r"""
## Common mistakes

- **Infinite loops**: forgetting to change the variable tested by the condition.
- **Off-by-one**: using `<=` where `<` is needed, or starting at 1 instead of 0 when indexing.
- **Modifying a container while iterating over it** with a range-for (adding or erasing elements invalidates the loop).
- **Unsigned counters going below zero**: `for (size_t i = n - 1; i >= 0; --i)` never ends because an unsigned value is always `>= 0`.
- **A stray semicolon**: `for (...);` or `while (...);` makes the loop body empty.
""", links=links("for", "while", "rangefor"))

patterns = L("Loop Patterns: Accumulators, Search, Primes and Menus", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- recognise the four loop patterns behind most programs: accumulate, count, search and filter,
- structure a menu-driven program with a loop and a `switch`,
- test a number for primality and explain why checking up to its square root is enough,
- read input until it ends.

## Four patterns

1. **Accumulate**: start with a neutral value (`0` for a sum, `1` for a product) and fold every item into it.
2. **Count**: increment a counter when an item satisfies a condition.
3. **Search**: look for the first item that matches and stop with `break` or `return`; remember whether anything was found (a `bool found` or the index).
4. **Filter and extract**: track a best value (largest, smallest) while you go.

Almost every exercise in this module combines two of these.

## Reading until the input ends

`while (std::cin >> value)` keeps reading while extraction succeeds; it stops cleanly at end of input or on bad input. Never write `while (!std::cin.eof())`, which processes the last value twice.

## Primality

A number `n > 1` is prime when no whole number from 2 up to `sqrt(n)` divides it. If `n` had a divisor larger than its square root, the matching partner divisor would be smaller than the square root and would have been found already. Writing the condition as `d * d <= n` avoids floating-point square roots.

## Menu-driven programs

A common shape is `do { show menu; read choice; switch (choice) { ... } } while (choice != 0);`. It combines everything from this module and appears in console tools, ATM simulations and admin utilities.
""", code=[
    C("Statistics of numbers read from input", r"""
#include <iostream>

int main() {
    int value;
    int count = 0, sum = 0, evens = 0;
    int largest = 0, smallest = 0;
    while (std::cin >> value) {
        if (count == 0) {
            largest = smallest = value;
        } else {
            if (value > largest) largest = value;
            if (value < smallest) smallest = value;
        }
        sum += value;
        if (value % 2 == 0) ++evens;
        ++count;
    }
    if (count == 0) {
        std::cout << "no data\n";
        return 0;
    }
    std::cout << "count=" << count << " sum=" << sum << " evens=" << evens
              << " min=" << smallest << " max=" << largest
              << " mean=" << static_cast<double>(sum) / count << '\n';
}
""", r"""
count=5 sum=44 evens=3 min=-3 max=20 mean=8.8
""", "Accumulate (`sum`), count (`count`, `evens`) and track extremes in one pass. The first value initialises both extremes, so negative numbers work. Division uses a `double` cast to avoid integer division.", stdin="12 7 -3 20 8\n"),
    C("Primes up to 50 and a primality test", r"""
#include <iostream>

bool is_prime(int n) {
    if (n < 2) return false;
    for (int d = 2; d * d <= n; ++d) {
        if (n % d == 0) return false;
    }
    return true;
}

int main() {
    int found = 0;
    for (int n = 1; n <= 50; ++n) {
        if (is_prime(n)) {
            std::cout << n << ' ';
            ++found;
        }
    }
    std::cout << "\n" << found << " primes\n";
}
""", r"""
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 
15 primes
""", "The loop test `d * d <= n` stops at the square root. For 49 it checks d = 2..7 and finds 7. Returning early from inside the loop is the 'search' pattern."),
    C("Menu loop with switch", r"""
#include <iostream>

int main() {
    double balance = 100.0;
    int choice;
    do {
        std::cout << "1) deposit  2) withdraw  3) show  0) quit\n";
        std::cin >> choice;
        switch (choice) {
            case 1: {
                double amount;
                std::cin >> amount;
                balance += amount;
                break;
            }
            case 2: {
                double amount;
                std::cin >> amount;
                if (amount > balance) {
                    std::cout << "insufficient funds\n";
                } else {
                    balance -= amount;
                }
                break;
            }
            case 3:
                std::cout << "balance " << balance << '\n';
                break;
            case 0:
                std::cout << "bye\n";
                break;
            default:
                std::cout << "unknown option\n";
        }
    } while (choice != 0);
}
""", r"""
1) deposit  2) withdraw  3) show  0) quit
1) deposit  2) withdraw  3) show  0) quit
insufficient funds
1) deposit  2) withdraw  3) show  0) quit
1) deposit  2) withdraw  3) show  0) quit
balance 120
1) deposit  2) withdraw  3) show  0) quit
unknown option
1) deposit  2) withdraw  3) show  0) quit
bye
""", "Braces around `case 1` and `case 2` give each `amount` its own scope. The scripted input deposits 50, tries to withdraw 500 (refused), withdraws 30, shows the balance, enters an invalid option and quits.", stdin="1 50\n2 500\n2 30\n3\n9\n0\n"),
], after=r"""
## Common mistakes

- Initialising a minimum with `0` when all data may be positive; start from the first element instead.
- Using integer division for an average.
- Testing primality up to `n` instead of up to the square root (correct but needlessly slow).
- Forgetting that `std::cin >> x` can fail; always test the stream.
""", links=links("while", "switch"))

practice = L("Practice: Control Flow Exercises", 60, r"""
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
""", code=[
    C("B2 solution: sum of digits", r"""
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
""", r"""
21
""", "For 90417: 7+1+4+0+9 = 21.", stdin="90417\n"),
    C("I1 solution: FizzBuzz", r"""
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
""", r"""
1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
""", "The combined test must come first, otherwise 15 would print only `Fizz`."),
    C("I2 solution: Euclid's algorithm", r"""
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
""", r"""
12 1 9
""", "84,36 -> 36,12 -> 12,0 so the result is 12. Coprime numbers give 1. `gcd(0, 9)` swaps once and returns 9."),
    C("A1 solution: guessing feedback", r"""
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
""", r"""
50: high
25: low
40: low
42: correct
attempts: 4
""", "The final guess (7) is never processed because `break` leaves the loop on the correct one."),
    C("Scenario solution: tiered electricity bill", r"""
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
""", r"""
  80 units:   320.00
 100 units:   400.00
 150 units:   700.00
 260 units:  1510.00
""", "The bill is computed from the top tier downwards, peeling off the units that belong to each tier. 260 units = 60 x 8.50 + 100 x 6.00 + 100 x 4.00."),
])

quiz = L("Quiz: Control Flow", 20, r"""
## Learning objectives

- Check your understanding of conditions, switch, loops and loop patterns.
""", quiz=[
    Q("mcq", "Which loop always executes its body at least once?", 2,
      "`do ... while` tests the condition after the body.",
      options=["while", "for", "do ... while", "range-based for"]),
    Q("truefalse", "In `a && b`, `b` is evaluated even when `a` is false.", False,
      "`&&` short-circuits: if `a` is false the result is already false and `b` is skipped."),
    Q("output", "What does this print?", "0 1 2 ",
      "The condition `i < 3` fails when i reaches 3, so the body runs for 0, 1 and 2.",
      code="for (int i = 0; i < 3; ++i) std::cout << i << ' ';"),
    Q("output", "What does this print?", "A B ",
      "Case 1 prints A and falls through into case 2, which prints B and breaks. Case 3 is not run.",
      code="switch (1) {\n  case 1: std::cout << \"A \";\n  case 2: std::cout << \"B \"; break;\n  case 3: std::cout << \"C \";\n}"),
    Q("multi", "Which of these are valid ways to leave a loop early?", [0, 2],
      "`break` leaves the innermost loop and `return` leaves the whole function. `continue` only skips to the next pass; `exit` is not a loop construct (and `std::exit` ends the program).",
      options=["break", "continue", "return inside the loop", "default"]),
    Q("fill", "Complete the range-based loop so that elements can be modified: `for (___ x : data) x *= 2;`", "auto&",
      "A reference (`auto&`) binds to the element itself; plain `auto` would modify a copy."),
    Q("debug", "The loop is meant to print 1 to 5 but never ends. Why?", "`i` is never incremented, so `i <= 5` stays true forever.",
      "The condition variable must change inside the body (add `++i`).",
      code="int i = 1;\nwhile (i <= 5) {\n    std::cout << i << ' ';\n}"),
    Q("mcq", "Why is `for (size_t i = n - 1; i >= 0; --i)` a bug?", 1,
      "`size_t` is unsigned, so `i >= 0` is always true and the loop never terminates (it wraps around).",
      options=["size_t is too small", "An unsigned value is always >= 0", "i is not initialised", "--i is not allowed"]),
    Q("short", "Why is testing divisors only up to sqrt(n) enough to decide primality?", "Any composite number has a divisor no larger than its square root, because its two co-factors cannot both exceed the square root.",
      "If n = a x b and both a and b were greater than sqrt(n), their product would exceed n."),
])

assignment = L("Assignment: Number Analyser with Menu", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- combine input-controlled loops, accumulators, extremum tracking, and counting in one program,
- write and call a dedicated helper function (`is_prime`) from inside a loop,
- verify ordering across consecutive sequence elements without out-of-bounds access,
- handle empty-input edge cases cleanly before indexing into a container.

## Design and edge-case notes

Read the count `n` first, then read exactly `n` integers into a `std::vector<int>`. If `n <= 0` (empty input), print `no data` and exit early so you never access `v[0]` on an empty vector. Note that negative numbers, `0`, and `1` are never prime, and repeated prime values in the input should all be counted and listed in input order.
""", assignment=A(
    "Number analyser",
    r"""
Write a program that first reads a count `n` and then `n` integers from standard input and prints a short analysis, then prints a list of the primes among them.
""",
    [
        "Read `n`, then `n` integers (use a loop; do not assume more than 100 values).",
        "Print count, sum, minimum, maximum and the number of even values.",
        "Print how many values are prime, followed by the primes in input order separated by spaces.",
        "Print `Sorted: yes` if the numbers were given in non-decreasing order, otherwise `Sorted: no`.",
        "Use a function `bool is_prime(int)`; avoid global variables; compile without warnings under `-Wall -Wextra`.",
    ],
    [("Correct input loop", 15), ("Sum, min, max, even count", 25), ("Prime detection with a function", 25),
     ("Sorted check", 15), ("Clean code, no warnings, clear names", 20)],
    ["Store the values in a `std::vector<int>` (it is introduced fully in Module 5: `push_back` appends).",
     "For the sorted test compare every value with the previous one and stop at the first decrease."],
    C("Number analyser reference solution", r"""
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
""", r"""
count 8, sum 74, min 1, max 20, evens 2
4 primes: 2 7 7 13
Sorted: no
""", "Input `8` values `9 2 15 7 7 20 1 13`: the numbers are not sorted (15 is followed by 7). The primes are 2, 7, 7 and 13.", stdin="8\n9 2 15 7 7 20 1 13\n"),
))

MODULE = M("Control Flow: Decisions and Loops",
           "Conditions, switch, the four loop forms, break and continue, loop patterns, primality and menu-driven programs.",
           [branching, loops, patterns], [practice], [quiz, assignment])

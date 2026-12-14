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

#### Example: Statistics of numbers read from input

```cpp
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
```

Input used for this run:

```text
12 7 -3 20 8
```

Expected output:

```text
count=5 sum=44 evens=3 min=-3 max=20 mean=8.8
```

Accumulate (`sum`), count (`count`, `evens`) and track extremes in one pass. The first value initialises both extremes, so negative numbers work. Division uses a `double` cast to avoid integer division.

#### Example: Primes up to 50 and a primality test

```cpp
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
```

Expected output:

```text
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 
15 primes
```

The loop test `d * d <= n` stops at the square root. For 49 it checks d = 2..7 and finds 7. Returning early from inside the loop is the 'search' pattern.

#### Example: Menu loop with switch

```cpp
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
```

Input used for this run:

```text
1 50
2 500
2 30
3
9
0
```

Expected output:

```text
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
```

Braces around `case 1` and `case 2` give each `amount` its own scope. The scripted input deposits 50, tries to withdraw 500 (refused), withdraws 30, shows the balance, enters an invalid option and quits.

## Common mistakes

- Initialising a minimum with `0` when all data may be positive; start from the first element instead.
- Using integer division for an average.
- Testing primality up to `n` instead of up to the square root (correct but needlessly slow).
- Forgetting that `std::cin >> x` can fail; always test the stream.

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

#### Example: Ticket price with if / else if

```cpp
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
```

Expected output:

```text
Age 4 pays 0
Age 12 pays 6.5
Age 35 pays 12
Age 70 pays 7
```

The chain is evaluated top to bottom and the first true condition wins, so the order of the tests matters: an age of 4 never reaches the later branches. `price` is assigned in every branch, so it is never read uninitialised.

#### Example: switch with fall-through and default

```cpp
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
```

Expected output:

```text
28 29 30 31 -1
```

Several labels share one result by stacking them. `return` leaves the function so no `break` is needed. Month 13 reaches `default`, which reports `-1` to signal an invalid month.

#### Example: Short-circuit evaluation guards a risky test

```cpp
#include <iostream>
#include <vector>

bool first_is_positive(const std::vector<int>& v) {
    return !v.empty() && v[0] > 0;   // v[0] is only read when the vector is not empty
}

int main() {
    std::cout << std::boolalpha;
    std::cout << first_is_positive({}) << ' ' << first_is_positive({5}) << ' ' << first_is_positive({-1}) << '\n';
}
```

Expected output:

```text
false true false
```

For the empty vector `!v.empty()` is false, so `v[0]` is never evaluated. Without the guard that read would be undefined behaviour. `std::boolalpha` prints `true`/`false` instead of 1/0.

#### Example: if with an initialiser

```cpp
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
```

Expected output:

```text
maya at example.com
invalid-address has no @ (find returned npos)
```

`at` exists only inside the if/else chain. `std::string::npos` is the special "not found" value returned by `find`.

## Common mistakes

- **`=` instead of `==`.** `if (x = 5)` assigns 5 and is always true. Compile with `-Wall`, which warns about it.
- **Missing `break`** in a `switch`, so the next case also runs.
- **Wrong order of overlapping tests**, such as testing `age >= 18` before `age >= 65` and never reaching the second.
- **Floating-point equality.** `0.1 + 0.2 == 0.3` is false; compare with a tolerance.
- **Declaring a variable directly in a `case`** without braces: jumping over its initialisation does not compile. Wrap the case body in `{ }`.

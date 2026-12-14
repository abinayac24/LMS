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

#### Example: Collatz sequence with while

```cpp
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
```

Expected output:

```text
27 reaches 1 after 111 steps, peak 9232
```

The loop count is not known in advance, which is why `while` fits. Each pass either halves an even number or applies `3n+1` to an odd one.

#### Example: do-while: validate input at least once

```cpp
#include <iostream>

int main() {
    int value;
    do {
        std::cout << "Enter a number from 1 to 10: ";
        std::cin >> value;
    } while (value < 1 || value > 10);
    std::cout << "\nAccepted " << value << '\n';
}
```

Input used for this run:

```text
0
42
7
```

Expected output:

```text
Enter a number from 1 to 10: Enter a number from 1 to 10: Enter a number from 1 to 10: 
Accepted 7
```

The program asks again until the number is inside the range. The input file supplies 0, 42 and then 7; the prompt is printed three times because the body ran three times.

#### Example: for, range-for, break and continue

```cpp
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
```

Expected output:

```text
sum before the zero (negatives skipped): 13
sum of everything: 33
```

`continue` jumps straight to `++i`; `break` leaves the loop on the zero, so 15 and 7 are never added. The range-for in the second part visits every element: 4-2+9+0+15+7.

#### Example: Nested loops: multiplication table

```cpp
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
```

Expected output:

```text
   1   2   3   4   5
   2   4   6   8  10
   3   6   9  12  15
   4   8  12  16  20
```

The outer loop produces rows, the inner loop columns; the newline after the inner loop ends each row. `std::setw(4)` right-aligns every number in a field of width 4.

## Common mistakes

- **Infinite loops**: forgetting to change the variable tested by the condition.
- **Off-by-one**: using `<=` where `<` is needed, or starting at 1 instead of 0 when indexing.
- **Modifying a container while iterating over it** with a range-for (adding or erasing elements invalidates the loop).
- **Unsigned counters going below zero**: `for (size_t i = n - 1; i >= 0; --i)` never ends because an unsigned value is always `>= 0`.
- **A stray semicolon**: `for (...);` or `while (...);` makes the loop body empty.

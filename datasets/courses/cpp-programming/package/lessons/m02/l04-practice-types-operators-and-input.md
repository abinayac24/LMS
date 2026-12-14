## Learning objectives

- Apply types, operators, input and formatting to small calculation programs.
- Spot integer-division and conversion bugs.

## Beginner exercises

1. **Temperature converter.** Read a temperature in Celsius and print it in Fahrenheit with one decimal (`F = C x 9 / 5 + 32`).
2. **Even or odd.** Read an integer and print `true` if it is even (use `%` and `std::boolalpha`).
3. **Circle.** Read a radius and print circumference and area with three decimals. Store pi as a `constexpr double`.

## Intermediate exercises

4. **Clock format.** Read a number of seconds and print it as `hh:mm:ss` with leading zeros.
5. **Average of three.** Read three integers and print their average with two decimals. Make sure `7 8 8` prints `7.67`, not `7.00`.

## Advanced exercise

6. **Change maker.** Read an amount in rupees (an integer) and print the minimum number of 500, 200, 100, 50, 20, 10, 5, 2 and 1 notes/coins using `/` and `%` only.

## Debugging exercise

This program should print the percentage of passed students (expected `Pass rate: 83.33%`), but prints `Pass rate: 0.00%`. Why?

```cpp
#include <iomanip>
#include <iostream>

int main() {
    int passed = 25;
    int total = 30;
    double rate = passed / total * 100;
    std::cout << std::fixed << std::setprecision(2) << "Pass rate: " << rate << "%\n";
}
```

**Answer.** `passed / total` is integer division: 25 / 30 is 0, and 0 x 100 is 0, which is only then converted to `double`. Fix: `double rate = static_cast<double>(passed) / total * 100;`.

## Real-world scenario: splitting a restaurant bill

Friends want to split a bill. The program reads the bill amount, the tip percentage and the number of people, then prints the tip, the grand total and each person's share with two decimals. A reference solution follows, together with solutions to exercises 1 and 4.

#### Example: Solution 1: Celsius to Fahrenheit

```cpp
#include <iomanip>
#include <iostream>

int main() {
    double celsius = 0.0;
    std::cin >> celsius;
    double fahrenheit = celsius * 9 / 5 + 32;
    std::cout << std::fixed << std::setprecision(1);
    std::cout << celsius << " C = " << fahrenheit << " F\n";
}
```

Input used for this run:

```text
36.6
```

Expected output:

```text
36.6 C = 97.9 F
```

36.6 x 9 / 5 + 32 = 97.88, which rounds to 97.9 with one decimal. Because `celsius` is a `double`, all arithmetic is real arithmetic.

#### Example: Solution 4: seconds to hh:mm:ss

```cpp
#include <iomanip>
#include <iostream>

int main() {
    int seconds = 0;
    std::cin >> seconds;
    int hours = seconds / 3600;
    int minutes = seconds % 3600 / 60;
    int secs = seconds % 60;
    std::cout << std::setfill('0')
              << std::setw(2) << hours << ':'
              << std::setw(2) << minutes << ':'
              << std::setw(2) << secs << '\n';
}
```

Input used for this run:

```text
3725
```

Expected output:

```text
01:02:05
```

3725 / 3600 = 1 hour; 3725 % 3600 = 125, and 125 / 60 = 2 minutes; 3725 % 60 = 5 seconds. `setfill('0')` with `setw(2)` adds the leading zeros (remember to repeat `setw` for each field).

#### Example: Scenario: bill splitter

```cpp
#include <iomanip>
#include <iostream>

int main() {
    double bill = 0.0;
    double tip_percent = 0.0;
    int people = 1;
    std::cin >> bill >> tip_percent >> people;

    double tip = bill * tip_percent / 100.0;
    double grand_total = bill + tip;
    double share = grand_total / people;

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Bill:        " << std::setw(9) << bill << '\n';
    std::cout << "Tip (" << static_cast<int>(tip_percent) << "%):   " << std::setw(9) << tip << '\n';
    std::cout << "Grand total: " << std::setw(9) << grand_total << '\n';
    std::cout << "Each of " << people << ":   " << std::setw(9) << share << '\n';
}
```

Input used for this run:

```text
1250 10 4
```

Expected output:

```text
Bill:          1250.00
Tip (10%):      125.00
Grand total:   1375.00
Each of 4:      343.75
```

- Three values are read in one statement; `>>` can be chained like `<<`.
- The tip is 10 % of 1250 = 125; the total 1375; each share 1375 / 4 = 343.75.
- `setw(9)` right-aligns the amounts so the decimal points line up. `static_cast<int>` prints the percentage without decimals despite `fixed`.

## Learning objectives

By the end of this assignment you will be able to:

- read mixed string and floating-point input from `std::cin` in a specified order,
- declare compile-time constants with `constexpr` and avoid magic numbers,
- perform floating-point arithmetic and format numeric columns with `std::fixed`, `std::setprecision`, and `std::setw`,
- select a rating label using the conditional operator (`?:`) based on numeric thresholds.

## Input and edge-case notes

Assume valid positive values for distance and fuel in the primary test case (`Rahul 420.5 31.2`). Pay close attention to column alignment: every numeric line prints a 15-character label (including spaces) followed by an 8-character right-aligned value with two decimal places. Test your binary by piping input from the command line so you can inspect alignment visually.

## Assignment: Fuel Efficiency Report

A transport company records each trip as: driver name (one word), kilometres driven and litres of fuel used. Write a program that reads one record from standard input and prints a small report. The fuel price is a fixed constant of 102.50 per litre.

### Requirements

1. Read the driver name, distance (km, `double`) and fuel (litres, `double`) from standard input in that order.
2. Store the fuel price as a `constexpr double`.
3. Print kilometres per litre, litres per 100 km and the fuel cost, each with exactly two decimals.
4. Print a rating: `Efficient` if km per litre is at least 15, otherwise `Average` if at least 10, otherwise `Poor`. (Use the conditional operator `cond ? a : b` or wait for Module 3's `if`.)
5. Align the labels and values as in the reference output.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct reading of input | 15 |
| Correct calculations | 30 |
| Exact two-decimal formatting and alignment | 20 |
| Rating logic | 15 |
| Named constant, clear names, no warnings | 20 |

### Hints

- Litres per 100 km = fuel / distance x 100.
- The conditional operator nests: `kmpl >= 15 ? "Efficient" : (kmpl >= 10 ? "Average" : "Poor")`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Fuel report reference solution

```cpp
#include <iomanip>
#include <iostream>
#include <string>

int main() {
    constexpr double price_per_litre = 102.50;

    std::string driver;
    double distance_km = 0.0;
    double fuel_litres = 0.0;
    std::cin >> driver >> distance_km >> fuel_litres;

    double km_per_litre = distance_km / fuel_litres;
    double litres_per_100 = fuel_litres / distance_km * 100.0;
    double cost = fuel_litres * price_per_litre;
    const char* rating = km_per_litre >= 15 ? "Efficient" : (km_per_litre >= 10 ? "Average" : "Poor");

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Driver:        " << driver << '\n';
    std::cout << "Distance (km): " << std::setw(8) << distance_km << '\n';
    std::cout << "Fuel (L):      " << std::setw(8) << fuel_litres << '\n';
    std::cout << "km per litre:  " << std::setw(8) << km_per_litre << '\n';
    std::cout << "L per 100 km:  " << std::setw(8) << litres_per_100 << '\n';
    std::cout << "Fuel cost:     " << std::setw(8) << cost << '\n';
    std::cout << "Rating:        " << rating << '\n';
}
```

Input used for this run:

```text
Rahul 420.5 31.2
```

Expected output:

```text
Driver:        Rahul
Distance (km):   420.50
Fuel (L):         31.20
km per litre:     13.48
L per 100 km:      7.42
Fuel cost:      3198.00
Rating:        Average
```

420.5 / 31.2 = 13.4775 (shown 13.48); 31.2 / 420.5 x 100 = 7.4197 (7.42); 31.2 x 102.5 = 3198. 13.48 is below 15 but at least 10, so the rating is `Average`. `const char*` holds the chosen string literal (pointers are explained in Module 6; a `std::string` would work as well).

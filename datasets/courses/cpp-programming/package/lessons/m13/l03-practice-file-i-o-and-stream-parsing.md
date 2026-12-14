## Learning objectives

By the end of this practice lesson you will be able to:

- process text files line by line and aggregate statistics,
- copy and transform files using streams without loading huge files completely into RAM,
- spot the classic `while (!in.eof())` double-read bug.

## Beginner

**B1. Line, word, and character counter.** Write a file with 3 lines, reopen it, and print total lines, whitespace-separated words, and characters.

## Intermediate

**I1. Log filter.** Read an input file of `[INFO]` / `[ERROR]` lines and write only `[ERROR]` lines with line numbers into a second output file.

## Advanced

**A1. Expense ledger summarizer.** Read `extra_files` (`expenses.csv` with `category,amount`) and print category subtotals formatted into a neat aligned table.

## Debugging exercise

```cpp
std::ifstream in("nums.txt"); // contains: 10 20
int x;
while (!in.eof()) {
    in >> x;
    std::cout << x << ' '; // BUG: prints "10 20 20 "!
}
```

**What is wrong?** After reading `20`, `eof()` is still `false` because the stream hasn't tried reading past `20` yet. The next `in >> x` fails at EOF, leaves `x == 20`, and prints `20` a second time! Write `while (in >> x)` instead.

## Real-world scenario: streaming log archiver

Server utilities stream multi-gigabyte logs line-by-line with `std::getline` and write filtered output directly to an output `ofstream`, keeping memory usage under a few kilobytes regardless of file size. Using `std::istringstream` per line isolates parsing errors to individual rows.

## Self-check extension

Extend the `expenses.csv` summarizer to also compute and print the percentage share of the grand total for each category. Guard against division by zero when the input file contains only a header row and zero transaction rows, and verify that trailing empty lines in the CSV do not produce blank categories.

#### Example: A1 solution: reading bundled expenses.csv and printing aligned summary

```cpp
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>

int main() {
    std::ifstream in("expenses.csv");
    if (!in) {
        std::cerr << "Cannot open expenses.csv\n";
        return 1;
    }
    std::map<std::string, double> totals;
    std::string line;
    std::getline(in, line); // skip header
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        std::istringstream row(line);
        std::string cat, amt_str;
        if (std::getline(row, cat, ',') && std::getline(row, amt_str)) {
            totals[cat] += std::stod(amt_str);
        }
    }

    std::cout << std::fixed << std::setprecision(2);
    double grand = 0.0;
    for (const auto& [cat, amt] : totals) {
        std::cout << std::left << std::setw(12) << cat << std::right << std::setw(8) << amt << '\n';
        grand += amt;
    }
    std::cout << std::left << std::setw(12) << "TOTAL" << std::right << std::setw(8) << grand << '\n';
}
```

Supporting file `expenses.csv`:

```text
category,amount
Cloud,120.50
Travel,45.00
Cloud,79.50
Meals,32.25
Travel,18.75
```

Expected output:

```text
Cloud         200.00
Meals          32.25
Travel         63.75
TOTAL         296.00
```

Reads `expenses.csv` from the current directory, skips the header line, aggregates by category in `std::map`, and prints a right-aligned currency column.

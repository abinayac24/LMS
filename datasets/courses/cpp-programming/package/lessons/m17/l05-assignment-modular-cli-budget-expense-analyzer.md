## Learning objectives

By the end of this assignment you will be able to:

- structure a namespace-isolated domain engine (`namespace ledger`) with clean separation from CLI argument handling,
- parse flags (`--category <name>`, `--min <amount>`) and load transaction data from a CSV file,
- include deterministic self-tests verifying filtering and summary totals.

## Design and edge-case notes

Read `transactions.csv` (`id,category,amount`), support optional filtering by category (`--category Food`) and minimum amount (`--min 20.0`), print matching rows and totals formatted to 2 decimals, and run built-in unit checks first so regressions fail immediately before processing input.

## Assignment: Modular CLI Budget & Expense Analyzer

Build a modular CLI expense analyzer organized under `namespace ledger` with `parse_flags`, `load_transactions`, `summarize`, and unit assertions, invoked with CLI arguments `--category Cloud --min 50` against `transactions.csv`.

### Requirements

1. Place domain types (`Transaction`, `Summary`) and functions inside `namespace ledger`.
2. Parse CLI flags `--category <cat>` and `--min <amt>` safely (handle missing flag arguments with non-zero exit).
3. Read `transactions.csv` (`id,category,amount`) and filter matching entries.
4. Print matched transaction count, total amount, and highest single expense to 2 decimal places.
5. Include a `run_unit_tests()` check invoked at startup (or via `--test`) verifying edge cases like empty filter results.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Namespace domain separation | 20 |
| CLI flag parsing & validation | 25 |
| CSV loading and filtering | 25 |
| Built-in unit tests | 15 |
| Zero warnings and exact formatting | 15 |

### Hints

- Pass `argc`/`argv` into `parse_cli(int argc, char* argv[])` and test filtering against a small in-memory vector in `run_unit_tests()`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: CLI expense analyzer reference solution

```cpp
#include <cassert>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <optional>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

namespace ledger {

struct Transaction {
    int id;
    std::string category;
    double amount;
};

struct FilterOptions {
    std::string file;
    std::optional<std::string> category;
    double min_amount = 0.0;
};

struct Summary {
    std::size_t count = 0;
    double total = 0.0;
    double max_amount = 0.0;
};

std::vector<Transaction> filter_tx(const std::vector<Transaction>& all,
                                   const std::optional<std::string>& cat,
                                   double min_amount) {
    std::vector<Transaction> out;
    for (const auto& t : all) {
        if (cat && t.category != *cat) continue;
        if (t.amount < min_amount) continue;
        out.push_back(t);
    }
    return out;
}

Summary summarize(const std::vector<Transaction>& items) {
    Summary s;
    for (const auto& t : items) {
        ++s.count;
        s.total += t.amount;
        if (t.amount > s.max_amount) s.max_amount = t.amount;
    }
    return s;
}

std::vector<Transaction> load_csv(const std::string& path) {
    std::ifstream in(path);
    std::vector<Transaction> out;
    std::string line;
    std::getline(in, line); // header
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        std::istringstream row(line);
        std::string id_s, cat, amt_s;
        if (std::getline(row, id_s, ',') && std::getline(row, cat, ',') && std::getline(row, amt_s)) {
            out.push_back({std::stoi(id_s), cat, std::stod(amt_s)});
        }
    }
    return out;
}

} // namespace ledger

void run_unit_tests() {
    std::vector<ledger::Transaction> sample{{1, "Cloud", 40.0}, {2, "Cloud", 120.0}, {3, "Food", 25.0}};
    auto f = ledger::filter_tx(sample, std::string("Cloud"), 50.0);
    assert(f.size() == 1 && f[0].id == 2);
    auto s = ledger::summarize(f);
    assert(s.count == 1 && s.total == 120.0 && s.max_amount == 120.0);
    auto empty_sum = ledger::summarize({});
    assert(empty_sum.count == 0 && empty_sum.total == 0.0);
}

int main(int argc, char* argv[]) {
    run_unit_tests();
    ledger::FilterOptions opt;
    for (int i = 1; i < argc; ++i) {
        std::string_view arg = argv[i];
        if (arg == "--category" && i + 1 < argc) opt.category = argv[++i];
        else if (arg == "--min" && i + 1 < argc) opt.min_amount = std::stod(argv[++i]);
        else opt.file = std::string(arg);
    }
    if (opt.file.empty()) {
        std::cerr << "Usage: analyzer [--category CAT] [--min AMT] <file.csv>\n";
        return 2;
    }

    auto all = ledger::load_csv(opt.file);
    auto matched = ledger::filter_tx(all, opt.category, opt.min_amount);
    auto sum = ledger::summarize(matched);

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Unit tests: OK\n";
    std::cout << "Matched: " << sum.count << ", Total: " << sum.total
              << ", Max: " << sum.max_amount << '\n';
}
```

Supporting file `transactions.csv`:

```text
id,category,amount
1,Cloud,35.00
2,Food,18.50
3,Cloud,145.25
4,Cloud,89.75
5,Travel,210.00
```

Expected output:

```text
Unit tests: OK
Matched: 2, Total: 235.00, Max: 145.25
```

Runs internal unit tests first, parses `--category Cloud --min 50 transactions.csv`, and prints filtered summary.

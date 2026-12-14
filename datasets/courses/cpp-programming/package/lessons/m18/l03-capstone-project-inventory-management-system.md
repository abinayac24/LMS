## Learning objectives

By the end of this capstone project you will be able to:

- architect a complete end-to-end C++20 application integrating classes, polymorphism/exceptions, STL containers, algorithms, file persistence, and smart pointers,
- design clean data invariants (unique SKU, non-negative stock, integer-cent pricing),
- implement interactive/batch command execution, reporting, and save/reload persistence with automated self-tests.

## Capstone overview

You will build an **Inventory Management System** for a warehouse/retail backend. Unlike toy exercises, your system must enforce strict business invariants, support undoable or validated stock adjustments, compute valuation analytics using `<algorithm>`/`<numeric>`, persist state to CSV and reload it cleanly into a fresh `InventoryStore` instance, and verify core workflows with automated assertions.

## Architecture guidance

- **Domain model (`Item`)**: SKU (unique non-empty string), name, category, quantity (`>= 0`), unit price in cents (`>= 0`), reorder threshold.
- **Exception types**: `InventoryError` (base), `DuplicateSkuError`, `InsufficientStockError`, `NotFoundError`.
- **Store (`InventoryStore`)**: stores items indexed cleanly (`std::map<std::string, Item>` for deterministic SKU-sorted iteration), supports `add_item`, `restock`, `sell`, `low_stock_items`, `total_valuation_cents`, `save_csv`, and `load_csv`.
- **Persistence & verification**: save inventory to a temporary CSV file, load it into a second `InventoryStore`, and assert both stores match identically before removing the temporary file.

## Assignment: Capstone: Inventory Management System

Design and implement a complete C++20 Inventory Management System supporting item registration, restocking, sales with stock validation, low-stock alerts, category/valuation analytics via STL algorithms, and CSV save/load round-trip persistence.

### Requirements

1. Define `struct Item` with `sku`, `name`, `category`, `quantity`, `unit_price_cents`, and `reorder_level`, enforcing `quantity >= 0` and `unit_price_cents >= 0`.
2. Define custom exceptions inheriting `std::runtime_error`: `DuplicateSkuError`, `NotFoundError`, and `InsufficientStockError`.
3. Implement `InventoryStore` using `std::map<std::string, Item>` with `add_item`, `restock`, `sell`, `find_item` (returning `std::optional<Item>`), `low_stock_items()`, and `total_valuation_cents()` (using `std::accumulate`).
4. Implement `save_csv(const std::filesystem::path&)` and `load_csv(const std::filesystem::path&)` with full round-trip fidelity.
5. Demonstrate normal operations, caught error paths (duplicate SKU, oversell), low-stock alerts, valuation report, and verified CSV round-trip in `main`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Domain model & invariants | 20 |
| Custom exceptions & error paths | 20 |
| STL store, optional lookup & algorithms | 25 |
| CSV save/load round-trip persistence | 20 |
| Automated checks, formatting & zero warnings | 15 |

### Hints

- Store money in `long long` cents so `total_valuation_cents()` is exact with zero floating-point drift, and format dollars only when printing.
- Use `std::accumulate(items_.begin(), items_.end(), 0LL, ...)` to compute total valuation cleanly.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Capstone Inventory Management System reference solution

```cpp
#include <algorithm>
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <optional>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

struct InventoryError : std::runtime_error { using std::runtime_error::runtime_error; };
struct DuplicateSkuError final : InventoryError { using InventoryError::InventoryError; };
struct NotFoundError final : InventoryError { using InventoryError::InventoryError; };
struct InsufficientStockError final : InventoryError { using InventoryError::InventoryError; };

struct Item {
    std::string sku;
    std::string name;
    std::string category;
    int quantity = 0;
    long long unit_price_cents = 0;
    int reorder_level = 5;

    long long total_value_cents() const noexcept {
        return static_cast<long long>(quantity) * unit_price_cents;
    }
    auto operator<=>(const Item&) const = default;
};

class InventoryStore {
public:
    void add_item(Item item) {
        if (item.sku.empty() || item.quantity < 0 || item.unit_price_cents < 0) {
            throw InventoryError("invalid item attributes");
        }
        if (!items_.emplace(item.sku, std::move(item)).second) {
            throw DuplicateSkuError("duplicate SKU");
        }
    }

    void restock(const std::string& sku, int qty) {
        if (qty <= 0) throw InventoryError("restock qty must be positive");
        auto it = items_.find(sku);
        if (it == items_.end()) throw NotFoundError("SKU not found: " + sku);
        it->second.quantity += qty;
    }

    void sell(const std::string& sku, int qty) {
        if (qty <= 0) throw InventoryError("sell qty must be positive");
        auto it = items_.find(sku);
        if (it == items_.end()) throw NotFoundError("SKU not found: " + sku);
        if (it->second.quantity < qty) {
            throw InsufficientStockError("insufficient stock for " + sku);
        }
        it->second.quantity -= qty;
    }

    std::optional<Item> find_item(const std::string& sku) const {
        auto it = items_.find(sku);
        if (it == items_.end()) return std::nullopt;
        return it->second;
    }

    std::vector<Item> low_stock_items() const {
        std::vector<Item> low;
        for (const auto& [sku, item] : items_) {
            if (item.quantity <= item.reorder_level) low.push_back(item);
        }
        return low;
    }

    long long total_valuation_cents() const {
        return std::accumulate(items_.begin(), items_.end(), 0LL,
                               [](long long acc, const auto& kv) {
                                   return acc + kv.second.total_value_cents();
                               });
    }

    void save_csv(const fs::path& path) const {
        std::ofstream out(path);
        if (!out) throw InventoryError("failed to open CSV for write");
        out << "sku,name,category,quantity,unit_price_cents,reorder_level\n";
        for (const auto& [sku, it] : items_) {
            out << it.sku << ',' << it.name << ',' << it.category << ','
                << it.quantity << ',' << it.unit_price_cents << ',' << it.reorder_level << '\n';
        }
    }

    static InventoryStore load_csv(const fs::path& path) {
        std::ifstream in(path);
        if (!in) throw InventoryError("failed to open CSV for read");
        InventoryStore store;
        std::string line;
        std::getline(in, line); // header
        while (std::getline(in, line)) {
            if (line.empty()) continue;
            std::istringstream row(line);
            std::string col;
            std::vector<std::string> cols;
            while (std::getline(row, col, ',')) cols.push_back(col);
            if (cols.size() != 6) throw InventoryError("corrupt CSV row");
            store.add_item({
                cols[0], cols[1], cols[2],
                std::stoi(cols[3]), std::stoll(cols[4]), std::stoi(cols[5])
            });
        }
        return store;
    }

    bool operator==(const InventoryStore& other) const = default;
    std::size_t size() const noexcept { return items_.size(); }

    void print_summary() const {
        std::cout << std::fixed << std::setprecision(2);
        for (const auto& [sku, it] : items_) {
            std::cout << "  " << sku << " | " << std::left << std::setw(16) << it.name
                      << " | qty=" << std::right << std::setw(3) << it.quantity
                      << " | val=$" << (static_cast<double>(it.total_value_cents()) / 100.0) << '\n';
        }
        std::cout << "Total inventory valuation: $"
                  << (static_cast<double>(total_valuation_cents()) / 100.0) << '\n';
    }

private:
    std::map<std::string, Item> items_;
};

int main() {
    InventoryStore store;
    store.add_item({"SKU-101", "Mechanical Keybd", "Peripherals", 12, 8500, 5});
    store.add_item({"SKU-102", "USB-C Dock", "Peripherals", 4, 12900, 5});
    store.add_item({"SKU-201", "27in Monitor", "Displays", 7, 29900, 3});

    store.restock("SKU-102", 3);
    store.sell("SKU-101", 8);

    try {
        store.add_item({"SKU-101", "Duplicate", "Test", 1, 100, 1});
    } catch (const DuplicateSkuError& e) {
        std::cout << "Expected error: " << e.what() << '\n';
    }
    try {
        store.sell("SKU-201", 99);
    } catch (const InsufficientStockError& e) {
        std::cout << "Expected error: " << e.what() << '\n';
    }

    store.print_summary();
    std::cout << "Low stock alerts:";
    for (const auto& it : store.low_stock_items()) {
        std::cout << ' ' << it.sku << '(' << it.quantity << ')';
    }
    std::cout << '\n';

    fs::path csv_path = fs::temp_directory_path() / "cpp101_capstone_inventory.csv";
    store.save_csv(csv_path);
    InventoryStore reloaded = InventoryStore::load_csv(csv_path);
    fs::remove(csv_path);

    assert(store == reloaded);
    std::cout << "CSV round-trip verified (" << reloaded.size() << " SKUs)\n";
}
```

Expected output:

```text
Expected error: duplicate SKU
Expected error: insufficient stock for SKU-201
  SKU-101 | Mechanical Keybd | qty=  4 | val=$340.00
  SKU-102 | USB-C Dock       | qty=  7 | val=$903.00
  SKU-201 | 27in Monitor     | qty=  7 | val=$2093.00
Total inventory valuation: $3336.00
Low stock alerts: SKU-101(4)
CSV round-trip verified (3 SKUs)
```

Demonstrates unique SKU checks, oversell rejection, valuation aggregation with `std::accumulate`, low-stock reporting, and verified CSV save/reload equality.

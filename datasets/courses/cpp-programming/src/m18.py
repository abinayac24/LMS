from h import L, C, Q, A, M
from links import links

revision = L("Course Revision and C++ Technical Interview Preparation", 60, r"""
## Learning objectives

By the end of this lesson you will be able to:

- synthesize core C++ principles across memory, OOP, templates, STL, RAII, and concurrency,
- answer common C++ technical interview questions clearly with concrete code examples,
- apply a pre-commit code-review checklist to catch lifetime, performance, and safety bugs.

## Big-picture C++ mental model

Modern C++ rests on four interlocking pillars:
1. **Value semantics & RAII**: prefer stack/value objects (`std::string`, `std::vector`, `std::unique_ptr`) whose destructors release resources deterministically.
2. **Zero-overhead abstractions**: templates, `constexpr`, `std::string_view`, and `std::ranges` express intent cleanly without runtime penalties unless you opt into `virtual` dispatch or `std::function`.
3. **Explicit ownership & const correctness**: pass read-only views by `const T&` or `std::string_view`, transfer exclusive ownership via `std::unique_ptr` and `std::move`, and mark observer methods `const`.
4. **Standard library first**: reach for `<algorithm>`, `<numeric>`, `std::map`/`unordered_map`, `std::optional`, and `std::scoped_lock` before writing custom low-level machinery.

## High-frequency interview topics

- **Pointer vs Reference**: references cannot be null or reseated; pointers can be `nullptr` and reassigned.
- **Virtual destructor**: mandatory whenever deleting derived objects through a `Base*`.
- **`std::vector` vs `std::list`**: contiguous cache-friendly memory beats linked-list pointer chasing in almost every workload.
- **Rule of Zero vs Five**: delegate ownership to smart pointers/containers whenever possible; if managing raw resources manually, define or `= delete` all five special members.
- **Data race vs race condition**: a data race is unsynchronized concurrent access with a write (undefined behaviour in C++); a race condition is a logical ordering bug even when individual operations are mutex-protected.
""", code=[
    C("Idiomatic modern C++20 mini-checklist in action", r"""
#include <algorithm>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

class Service {
public:
    virtual ~Service() = default;
    virtual std::string_view name() const noexcept = 0;
};

class CacheService final : public Service {
public:
    std::string_view name() const noexcept override { return "CacheService"; }
};

std::optional<int> find_index(const std::vector<int>& v, int target) {
    auto it = std::find(v.begin(), v.end(), target);
    if (it == v.end()) return std::nullopt;
    return static_cast<int>(it - v.begin());
}

int main() {
    std::unique_ptr<Service> svc = std::make_unique<CacheService>();
    std::cout << "Running: " << svc->name() << '\n';

    std::vector<int> ids{101, 205, 309, 412};
    if (auto idx = find_index(ids, 309)) {
        std::cout << "Found 309 at index " << *idx << '\n';
    }
}
""", r"""
Running: CacheService
Found 309 at index 2
""", "Combines `virtual ~Service()`, `final`, `override`, `noexcept`, `std::string_view`, `std::unique_ptr`, `std::optional`, and `std::find` in 25 lines."),
], links=links("cpp20", "guidelines", "isocpp"))

checklist = L("Practice: Code Review & Debugging Drills", 45, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- audit C++ snippets for dangling views, object slicing, missing `const`, and unsafe concurrency,
- refactor legacy raw-pointer C++ into safe, idiomatic C++20.

## Code review drills

Review each pattern carefully and understand *why* the naive version fails before adopting the modern C++20 fix:

1. **Dangling view**: returning `std::string_view` bound to a local `std::string` creates an immediate use-after-free bug -> always return `std::string` by value when the function owns or builds the text.
2. **Object slicing**: writing `for (Shape s : shapes)` copies only the `Base` slice and destroys polymorphic behaviour -> iterate by `for (const auto& s : shapes)` (or store `std::unique_ptr<Shape>`).
3. **Missing virtual destructor**: `class Base { virtual void f(); };` skips derived cleanup when deleted via `Base*` -> declare `virtual ~Base() = default;`.
4. **Map insertion on read**: `if (m[k] == 0)` mutates the map by inserting missing keys -> use `m.contains(k)` or `if (auto it = m.find(k); it != m.end() && it->second == 0)`.
5. **Side effects in assert**: `assert(save());` disappears completely under `-DNDEBUG` release builds -> execute `bool ok = save();` unconditionally and handle failures explicitly.

## Real-world refactoring drill

Modernizing a legacy `Item* create_item()` + manual `delete` loop into `std::vector<std::unique_ptr<Item>>` eliminates manual `delete` bookkeeping, prevents leaks if an exception is thrown mid-loop, and communicates ownership directly in the function signature. Apply the same checklist before merging any C++ pull request: check ownership, check `const`, check exception safety, and compile with `-Wall -Wextra`. Developing the habit of reading compiler diagnostics carefully and running sanitizers on small test inputs prevents the most expensive memory and lifetime bugs long before production deployment.
""", code=[
    C("Before/after refactoring: safe polymorphic registry", r"""
#include <iostream>
#include <memory>
#include <string>
#include <vector>

struct Plugin {
    virtual ~Plugin() = default;
    virtual std::string run() const = 0;
};

struct UpperPlugin final : Plugin {
    std::string run() const override { return "UPPER_OK"; }
};

struct AuditPlugin final : Plugin {
    std::string run() const override { return "AUDIT_OK"; }
};

int main() {
    std::vector<std::unique_ptr<Plugin>> plugins;
    plugins.push_back(std::make_unique<UpperPlugin>());
    plugins.push_back(std::make_unique<AuditPlugin>());

    for (const auto& p : plugins) {
        std::cout << p->run() << '\n';
    }
}
""", r"""
UPPER_OK
AUDIT_OK
""", "Zero raw `new`/`delete`, virtual destructor ensures derived cleanup, and `const auto&` prevents copying `unique_ptr`."),
])

capstone = L("Capstone Project: Inventory Management System", 120, r"""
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
""", assignment=A(
    "Capstone: Inventory Management System",
    r"""
Design and implement a complete C++20 Inventory Management System supporting item registration, restocking, sales with stock validation, low-stock alerts, category/valuation analytics via STL algorithms, and CSV save/load round-trip persistence.
""",
    [
        "Define `struct Item` with `sku`, `name`, `category`, `quantity`, `unit_price_cents`, and `reorder_level`, enforcing `quantity >= 0` and `unit_price_cents >= 0`.",
        "Define custom exceptions inheriting `std::runtime_error`: `DuplicateSkuError`, `NotFoundError`, and `InsufficientStockError`.",
        "Implement `InventoryStore` using `std::map<std::string, Item>` with `add_item`, `restock`, `sell`, `find_item` (returning `std::optional<Item>`), `low_stock_items()`, and `total_valuation_cents()` (using `std::accumulate`).",
        "Implement `save_csv(const std::filesystem::path&)` and `load_csv(const std::filesystem::path&)` with full round-trip fidelity.",
        "Demonstrate normal operations, caught error paths (duplicate SKU, oversell), low-stock alerts, valuation report, and verified CSV round-trip in `main`.",
    ],
    [("Domain model & invariants", 20), ("Custom exceptions & error paths", 20),
     ("STL store, optional lookup & algorithms", 25), ("CSV save/load round-trip persistence", 20),
     ("Automated checks, formatting & zero warnings", 15)],
    ["Store money in `long long` cents so `total_valuation_cents()` is exact with zero floating-point drift, and format dollars only when printing.",
     "Use `std::accumulate(items_.begin(), items_.end(), 0LL, ...)` to compute total valuation cleanly."],
    C("Capstone Inventory Management System reference solution", r"""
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
""", r"""
Expected error: duplicate SKU
Expected error: insufficient stock for SKU-201
  SKU-101 | Mechanical Keybd | qty=  4 | val=$340.00
  SKU-102 | USB-C Dock       | qty=  7 | val=$903.00
  SKU-201 | 27in Monitor     | qty=  7 | val=$2093.00
Total inventory valuation: $3336.00
Low stock alerts: SKU-101(4)
CSV round-trip verified (3 SKUs)
""", "Demonstrates unique SKU checks, oversell rejection, valuation aggregation with `std::accumulate`, low-stock reporting, and verified CSV save/reload equality."),
))

final_exam = L("Final Assessment: Comprehensive C++20 Mastery", 45, r"""
## Learning objectives

By the end of this final assessment you will be able to:

- demonstrate comprehensive mastery across core syntax, memory safety, OOP, templates, STL, exceptions, RAII, concurrency, and C++20 features,
- verify readiness for real-world C++ development and technical interviews.

## Assessment instructions

Attempt every question without consulting reference documentation first, then verify your reasoning against the answer key explanations below.
""", quiz=[
    Q("mcq", "Which parameter type should a function accept when it only reads a caller's `std::string` or string literal without copying?", 2,
      "`std::string_view` borrows a pointer + length for literals, `std::string`, and substrings with zero heap allocation.",
      options=["std::string", "std::string&", "std::string_view", "const char* only"]),
    Q("mcq", "What happens when a derived object is deleted through a `Base*` whose class lacks a `virtual` destructor?", 1,
      "Only `~Base()` runs and the derived destructor is skipped, causing undefined behaviour and resource leaks.",
      options=["Derived destructor runs automatically anyway", "Undefined behaviour and Derived destructor is skipped", "A compile error always occurs", "Memory is freed by garbage collection"]),
    Q("mcq", "Which smart pointer breaks parent-child reference cycles among `std::shared_ptr` nodes?", 3,
      "`std::weak_ptr` observes a `shared_ptr`-managed object without incrementing the strong reference count.",
      options=["std::unique_ptr", "std::auto_ptr", "std::shared_ptr", "std::weak_ptr"]),
    Q("mcq", "Which STL container guarantees $O(1)$ average lookup by key when sorted order is NOT needed?", 0,
      "`std::unordered_map` uses a hash table with $O(1)$ average lookup.",
      options=["std::unordered_map", "std::map", "std::vector", "std::deque"]),
    Q("truefalse", "Writing `return std::move(local_obj);` for a local variable returned by value improves performance over `return local_obj;`.", False,
      "Explicit `std::move` on a local return blocks copy elision (NRVO); plain `return local_obj;` is optimal."),
    Q("truefalse", "A `std::jthread` in C++20 joins automatically in its destructor when leaving scope.", True,
      "`std::jthread` fixes `std::thread`'s `std::terminate()` pitfall by joining automatically on destruction."),
    Q("output", "What does this C++20 snippet output?", 1,
      "`std::views::filter` keeps `2, 4` and `std::views::transform` doubles them to `4 8`.",
      code=r"""
std::vector<int> v{1, 2, 3, 4};
for (int x : v | std::views::filter([](int n){ return n % 2 == 0; })
               | std::views::transform([](int n){ return n * 2; })) {
    std::cout << x << ' ';
}
""", options=["2 4 ", "4 8 ", "2 4 6 8 ", "1 4 3 8 "]),
    Q("fill", "Which C++20 operator lets you generate all six comparison operators (`==, !=, <, <=, >, >=`) with `= default`?", "<=>",
      "The three-way comparison (spaceship) operator `<=>` defaulted in a class synthesizes all relational and equality comparisons."),
    Q("short", "Explain why `std::accumulate(v.begin(), v.end(), 0)` on a `std::vector<double>` produces an inaccurate sum and how to fix it.",
      "Passing integer `0` deduces the accumulator type as `int`, truncating every `double` element on addition; pass `0.0` instead.",
      "Always match the accumulator seed type to the desired precision."),
    Q("short", "State the difference between the Rule of Zero and the Rule of Five.",
      "Rule of Zero composes standard RAII members (`vector`, `string`, `unique_ptr`) and writes no custom destructor or copy/move ops; Rule of Five explicitly defines or `= default`/`= delete` all five special members when managing a raw resource directly.",
      "Prefer the Rule of Zero wherever possible."),
])

MODULE = M("Capstone Project, Revision and Final Assessment",
           "Course-wide synthesis, C++ interview preparation, code-review drills, capstone Inventory Management System and final assessment.",
           [revision], [checklist], [capstone, final_exam],
           concepts_title="Revision & interview prep")

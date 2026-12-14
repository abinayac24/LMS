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

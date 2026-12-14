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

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

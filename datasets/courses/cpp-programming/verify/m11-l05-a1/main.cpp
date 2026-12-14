#include <algorithm>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <numeric>
#include <string>
#include <vector>

struct Sale {
    std::string region;
    std::string item;
    int units;
    double unit_price;

    double revenue() const { return units * unit_price; }
};

int main() {
    std::vector<Sale> sales{
        {"North", "Router", 4, 120.00},
        {"South", "Switch", 3, 210.00},
        {"North", "Cable", 15, 12.50},
        {"North", "Firewall", 2, 340.00},
        {"East", "Router", 5, 120.00},
        {"North", "Adapter", 10, 18.75},
    };

    std::vector<Sale> north;
    std::copy_if(sales.begin(), sales.end(), std::back_inserter(north),
                 [](const Sale& s) { return s.region == "North"; });

    std::sort(north.begin(), north.end(), [](const Sale& a, const Sale& b) {
        if (a.revenue() != b.revenue()) return a.revenue() > b.revenue();
        return a.item < b.item;
    });

    std::vector<double> revs;
    std::transform(north.begin(), north.end(), std::back_inserter(revs),
                   [](const Sale& s) { return s.revenue(); });

    double total = std::accumulate(revs.begin(), revs.end(), 0.0);
    double avg = north.empty() ? 0.0 : total / static_cast<double>(north.size());
    bool has_large = std::any_of(north.begin(), north.end(),
                                 [](const Sale& s) { return s.revenue() > 500.0; });

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "North orders: " << north.size() << ", total=" << total << ", avg=" << avg << '\n';
    std::cout << "Top 2 North orders:\n";
    for (std::size_t i = 0; i < std::min<std::size_t>(2, north.size()); ++i) {
        std::cout << "  " << north[i].item << ": " << north[i].revenue() << '\n';
    }
    std::cout << "Any order > 500.00: " << std::boolalpha << has_large << '\n';
}

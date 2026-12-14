#include <algorithm>
#include <iostream>
#include <iterator>
#include <numeric>
#include <string>
#include <vector>

struct Product {
    std::string name;
    double price;
};

int main() {
    std::vector<Product> catalog{
        {"Keyboard", 79.50},
        {"Mouse", 29.00},
        {"Monitor", 249.99},
        {"Cable", 12.50},
    };

    std::sort(catalog.begin(), catalog.end(),
              [](const Product& a, const Product& b) { return a.price < b.price; });

    for (const auto& p : catalog) {
        std::cout << p.name << ": " << p.price << '\n';
    }

    std::vector<double> prices;
    std::transform(catalog.begin(), catalog.end(), std::back_inserter(prices),
                   [](const Product& p) { return p.price; });

    double total = std::accumulate(prices.begin(), prices.end(), 0.0);
    int under_50 = static_cast<int>(std::count_if(prices.begin(), prices.end(),
                                                  [](double x) { return x < 50.0; }));
    std::cout << "Total=" << total << ", under 50=" << under_50 << '\n';
}

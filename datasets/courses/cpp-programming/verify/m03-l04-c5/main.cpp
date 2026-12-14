#include <iomanip>
#include <iostream>

double bill(int units) {
    double total = 0.0;
    if (units > 200) {
        total += (units - 200) * 8.50;
        units = 200;
    }
    if (units > 100) {
        total += (units - 100) * 6.00;
        units = 100;
    }
    total += units * 4.00;
    return total;
}

int main() {
    std::cout << std::fixed << std::setprecision(2);
    for (int u : {80, 100, 150, 260}) {
        std::cout << std::setw(4) << u << " units: " << std::setw(8) << bill(u) << '\n';
    }
}

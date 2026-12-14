#include <iomanip>
#include <iostream>

int main() {
    double bill = 0.0;
    double tip_percent = 0.0;
    int people = 1;
    std::cin >> bill >> tip_percent >> people;

    double tip = bill * tip_percent / 100.0;
    double grand_total = bill + tip;
    double share = grand_total / people;

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Bill:        " << std::setw(9) << bill << '\n';
    std::cout << "Tip (" << static_cast<int>(tip_percent) << "%):   " << std::setw(9) << tip << '\n';
    std::cout << "Grand total: " << std::setw(9) << grand_total << '\n';
    std::cout << "Each of " << people << ":   " << std::setw(9) << share << '\n';
}

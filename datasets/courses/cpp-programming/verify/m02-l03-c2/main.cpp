#include <iomanip>
#include <iostream>

int main() {
    double pen = 1.5;
    double notebook = 12.75;
    double bag = 899.0;

    std::cout << std::fixed << std::setprecision(2);
    std::cout << std::left << std::setw(10) << "Item" << std::right << std::setw(8) << "Cost" << '\n';
    std::cout << std::left << std::setw(10) << "Pen" << std::right << std::setw(8) << pen << '\n';
    std::cout << std::left << std::setw(10) << "Notebook" << std::right << std::setw(8) << notebook << '\n';
    std::cout << std::left << std::setw(10) << "Bag" << std::right << std::setw(8) << bag << '\n';
    std::cout << std::left << std::setw(10) << "Total" << std::right << std::setw(8) << pen + notebook + bag << '\n';

    std::cout << "Order number: " << std::setfill('0') << std::setw(6) << 4217 << '\n';
    std::cout << std::setfill(' ');
    std::cout << std::setprecision(4) << "Pi to 4 places: " << 3.14159265 << '\n';
}

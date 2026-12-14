#include <iomanip>
#include <iostream>

int main() {
    double celsius = 0.0;
    std::cin >> celsius;
    double fahrenheit = celsius * 9 / 5 + 32;
    std::cout << std::fixed << std::setprecision(1);
    std::cout << celsius << " C = " << fahrenheit << " F\n";
}

#include <iostream>

int main() {
    int a = 7;
    int b(8);
    int c{9};
    int d{};
    auto e = 2.5;
    auto f = 10;

    const double pi = 3.14159;
    constexpr int days_per_week = 7;
    constexpr int hours_per_week = days_per_week * 24;

    std::cout << a << ' ' << b << ' ' << c << ' ' << d << '\n';
    std::cout << "e * f = " << e * f << '\n';
    std::cout << "Area of a circle with r = 2: " << pi * 2 * 2 << '\n';
    std::cout << "Hours per week: " << hours_per_week << '\n';
}

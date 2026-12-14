#include <cmath>
#include <iomanip>
#include <iostream>

double monthly_rate(double annual_percent) { return annual_percent / 12.0 / 100.0; }

double emi(double principal, double annual_percent, int months) {
    double r = monthly_rate(annual_percent);
    double growth = std::pow(1.0 + r, months);
    return principal * r * growth / (growth - 1.0);
}

int main() {
    std::cout << std::fixed << std::setprecision(2);
    double m = emi(500000, 9.0, 60);
    std::cout << "EMI: " << m << '\n';
    std::cout << "Total paid: " << m * 60 << '\n';
    std::cout << "Interest: " << m * 60 - 500000 << '\n';
}

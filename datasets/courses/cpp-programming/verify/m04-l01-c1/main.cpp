#include <iostream>
#include <string>

double average(double a, double b) { return (a + b) / 2; }

bool is_leap_year(int year) {
    return (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
}

void print_banner(const std::string& title) {
    std::cout << "== " << title << " ==\n";
}

int main() {
    print_banner("Results");
    std::cout << "average(7, 10) = " << average(7, 10) << '\n';
    for (int y : {1900, 2000, 2024, 2025}) {
        std::cout << y << (is_leap_year(y) ? " is" : " is not") << " a leap year\n";
    }
}

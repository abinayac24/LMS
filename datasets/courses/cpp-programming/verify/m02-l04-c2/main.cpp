#include <iomanip>
#include <iostream>

int main() {
    int seconds = 0;
    std::cin >> seconds;
    int hours = seconds / 3600;
    int minutes = seconds % 3600 / 60;
    int secs = seconds % 60;
    std::cout << std::setfill('0')
              << std::setw(2) << hours << ':'
              << std::setw(2) << minutes << ':'
              << std::setw(2) << secs << '\n';
}

#include <iostream>

int days_in(int month, bool leap) {
    switch (month) {
        case 2:
            return leap ? 29 : 28;
        case 4:
        case 6:
        case 9:
        case 11:
            return 30;
        case 1: case 3: case 5: case 7: case 8: case 10: case 12:
            return 31;
        default:
            return -1;
    }
}

int main() {
    std::cout << days_in(2, false) << ' ' << days_in(2, true) << ' ' << days_in(6, false)
              << ' ' << days_in(12, false) << ' ' << days_in(13, false) << '\n';
}

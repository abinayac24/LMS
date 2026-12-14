#include <iostream>

int main() {
    int n = 27;
    int steps = 0;
    int peak = n;
    while (n != 1) {
        n = (n % 2 == 0) ? n / 2 : 3 * n + 1;
        ++steps;
        if (n > peak) peak = n;
    }
    std::cout << "27 reaches 1 after " << steps << " steps, peak " << peak << '\n';
}

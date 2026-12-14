#include <iostream>

int gcd(int a, int b) {
    while (b != 0) {
        int r = a % b;
        a = b;
        b = r;
    }
    return a;
}

int main() {
    std::cout << gcd(84, 36) << ' ' << gcd(17, 5) << ' ' << gcd(0, 9) << '\n';
}

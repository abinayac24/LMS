#include <iostream>

bool is_even(int n) { return n % 2 == 0; }

int max3(int a, int b, int c) {
    int m = a;
    if (b > m) m = b;
    if (c > m) m = c;
    return m;
}

int main() {
    for (int i = 1; i <= 10; ++i) {
        if (is_even(i)) std::cout << i << ' ';
    }
    std::cout << '\n' << max3(3, 9, 5) << ' ' << max3(9, 3, 5) << ' ' << max3(5, 3, 9) << '\n';
}

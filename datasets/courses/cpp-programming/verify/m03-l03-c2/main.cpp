#include <iostream>

bool is_prime(int n) {
    if (n < 2) return false;
    for (int d = 2; d * d <= n; ++d) {
        if (n % d == 0) return false;
    }
    return true;
}

int main() {
    int found = 0;
    for (int n = 1; n <= 50; ++n) {
        if (is_prime(n)) {
            std::cout << n << ' ';
            ++found;
        }
    }
    std::cout << "\n" << found << " primes\n";
}

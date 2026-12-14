#include <iostream>
#include <vector>

bool is_prime(int n) {
    if (n < 2) return false;
    for (int d = 2; d * d <= n; ++d) {
        if (n % d == 0) return false;
    }
    return true;
}

int main() {
    int n;
    std::cin >> n;
    std::vector<int> v;
    for (int i = 0; i < n; ++i) {
        int x;
        std::cin >> x;
        v.push_back(x);
    }
    if (v.empty()) {
        std::cout << "no data\n";
        return 0;
    }
    long long sum = 0;
    int lo = v[0], hi = v[0], evens = 0;
    bool sorted = true;
    for (std::size_t i = 0; i < v.size(); ++i) {
        sum += v[i];
        if (v[i] < lo) lo = v[i];
        if (v[i] > hi) hi = v[i];
        if (v[i] % 2 == 0) ++evens;
        if (i > 0 && v[i] < v[i - 1]) sorted = false;
    }
    std::cout << "count " << v.size() << ", sum " << sum << ", min " << lo << ", max " << hi
              << ", evens " << evens << '\n';
    int primes = 0;
    std::vector<int> found;
    for (int x : v) {
        if (is_prime(x)) {
            ++primes;
            found.push_back(x);
        }
    }
    std::cout << primes << " primes:";
    for (int p : found) std::cout << ' ' << p;
    std::cout << '\n';
    std::cout << "Sorted: " << (sorted ? "yes" : "no") << '\n';
}

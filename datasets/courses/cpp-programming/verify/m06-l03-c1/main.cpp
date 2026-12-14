#include <array>
#include <iostream>
#include <vector>

void min_max(const std::vector<int>& v, int& out_min, int& out_max) {
    out_min = out_max = v[0];
    for (int x : v) {
        if (x < out_min) out_min = x;
        if (x > out_max) out_max = x;
    }
}

bool try_increment(int* p) {
    if (!p) return false;
    ++(*p);
    return true;
}

int main() {
    int lo = 0, hi = 0;
    min_max({8, 3, 15, 2, 11}, lo, hi);
    std::cout << "min=" << lo << " max=" << hi << '\n';

    int v = 41;
    std::cout << std::boolalpha << try_increment(&v) << " v=" << v
              << ", null=" << try_increment(nullptr) << '\n';

    std::array<int, 6> a{1, 2, 3, 4, 5, 6};
    int* left = a.data();
    int* right = a.data() + a.size() - 1;
    while (left < right) {
        int tmp = *left;
        *left = *right;
        *right = tmp;
        ++left;
        --right;
    }
    for (int x : a) std::cout << x << ' ';
    std::cout << '\n';
}

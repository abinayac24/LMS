#include <iostream>
#include <vector>

int binary_search(const std::vector<int>& v, int target, int lo, int hi) {
    if (lo > hi) return -1;
    int mid = lo + (hi - lo) / 2;
    if (v[mid] == target) return mid;
    return v[mid] < target ? binary_search(v, target, mid + 1, hi) : binary_search(v, target, lo, mid - 1);
}

int gcd(int a, int b) { return b == 0 ? a : gcd(b, a % b); }

int main() {
    std::vector<int> sorted{2, 5, 8, 12, 16, 23, 38, 56, 72, 91};
    std::cout << binary_search(sorted, 23, 0, static_cast<int>(sorted.size()) - 1) << ' '
              << binary_search(sorted, 7, 0, static_cast<int>(sorted.size()) - 1) << '\n';
    std::cout << gcd(1071, 462) << '\n';
}

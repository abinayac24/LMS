#include <algorithm>
#include <cmath>
#include <iostream>
#include <vector>

int sum(const std::vector<int>& v);
double mean(const std::vector<int>& v);
int value_range(const std::vector<int>& v);
bool contains(const std::vector<int>& v, int x);
long long product(const std::vector<int>& v, std::size_t from);
void describe(int n);
void describe(double d);

int main() {
    std::vector<int> data{3, 8, 1, 9, 4};
    std::cout << "sum " << sum(data) << ", mean " << mean(data) << ", range " << value_range(data) << '\n';
    std::cout << "contains 9: " << std::boolalpha << contains(data, 9) << ", contains 5: " << contains(data, 5) << '\n';
    std::cout << "product " << product(data, 0) << '\n';
    describe(7);
    describe(3.14159);
}

int sum(const std::vector<int>& v) {
    int total = 0;
    for (int x : v) total += x;
    return total;
}

double mean(const std::vector<int>& v) {
    return v.empty() ? 0.0 : static_cast<double>(sum(v)) / static_cast<double>(v.size());
}

int value_range(const std::vector<int>& v) {
    if (v.empty()) return 0;
    auto [lo, hi] = std::minmax_element(v.begin(), v.end());
    return *hi - *lo;
}

bool contains(const std::vector<int>& v, int x) {
    return std::find(v.begin(), v.end(), x) != v.end();
}

long long product(const std::vector<int>& v, std::size_t from) {
    if (from == v.size()) return 1;
    return v[from] * product(v, from + 1);
}

void describe(int n) { std::cout << n << (n % 2 == 0 ? " is even" : " is odd") << '\n'; }
void describe(double d) { std::cout << "about " << std::lround(d) << '\n'; }

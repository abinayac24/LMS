#include <iostream>
#include <vector>

bool first_is_positive(const std::vector<int>& v) {
    return !v.empty() && v[0] > 0;   // v[0] is only read when the vector is not empty
}

int main() {
    std::cout << std::boolalpha;
    std::cout << first_is_positive({}) << ' ' << first_is_positive({5}) << ' ' << first_is_positive({-1}) << '\n';
}

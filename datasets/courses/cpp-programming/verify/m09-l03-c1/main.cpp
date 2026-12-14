#include <compare>
#include <concepts>
#include <iomanip>
#include <iostream>
#include <string>

template <std::totally_ordered T>
const T& min_of(const T& a, const T& b) {
    return a < b ? a : b;
}

struct Duration {
    int seconds = 0;
    auto operator<=>(const Duration&) const = default;
    friend Duration operator+(Duration a, Duration b) { return {a.seconds + b.seconds}; }
    friend std::ostream& operator<<(std::ostream& os, Duration d) {
        return os << (d.seconds / 60) << ':' << std::setw(2) << std::setfill('0') << (d.seconds % 60);
    }
};

int main() {
    std::cout << min_of(9, 4) << ' ' << min_of(std::string("pear"), std::string("apple")) << '\n';
    Duration d1{95}, d2{140};
    Duration sum = d1 + d2;
    std::cout << d1 << " + " << d2 << " = " << sum << " (d1 < d2: "
              << std::boolalpha << (d1 < d2) << ")\n";
}

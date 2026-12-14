#include <iostream>

constexpr int square(int x) { return x * x; }

[[nodiscard]] bool in_range(int value, int lo, int hi) { return value >= lo && value <= hi; }

int main() {
    constexpr int area = square(12);       // computed by the compiler
    static_assert(area == 144, "square is broken");
    std::cout << area << '\n';
    if (in_range(7, 1, 10)) std::cout << "7 is in range\n";
    // in_range(7, 1, 10);  // warning: ignoring return value of a [[nodiscard]] function
}

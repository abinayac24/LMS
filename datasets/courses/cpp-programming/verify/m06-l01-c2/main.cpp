#include <array>
#include <iostream>

int sum_range(const int* begin, const int* end) {
    int total = 0;
    for (const int* p = begin; p != end; ++p) {
        total += *p;
    }
    return total;
}

int main() {
    std::array<int, 5> nums{10, 20, 30, 40, 50};
    const int* start = nums.data();
    const int* finish = start + nums.size();
    std::cout << "Total: " << sum_range(start, finish) << '\n';
    std::cout << "Middle three: " << sum_range(start + 1, finish - 1) << '\n';
}

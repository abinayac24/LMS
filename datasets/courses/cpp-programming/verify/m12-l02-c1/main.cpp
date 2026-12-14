#include <cassert>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

static_assert(sizeof(std::int64_t) == 8, "int64_t must be 64 bits");

// Strong exception guarantee: either all items are added or vector is unchanged
void append_positive(std::vector<int>& target, const std::vector<int>& batch) {
    std::vector<int> staging = target;
    for (int x : batch) {
        if (x <= 0) throw std::invalid_argument("batch contains non-positive value");
        staging.push_back(x);
    }
    target.swap(staging); // swap is noexcept!
}

int main() {
    std::vector<int> nums{10, 20};
    try {
        append_positive(nums, {30, -5});
    } catch (const std::exception& e) {
        std::cout << "Caught: " << e.what() << '\n';
    }
    assert(nums.size() == 2);
    std::cout << "nums unchanged, size=" << nums.size() << ": " << nums[0] << ' ' << nums[1] << '\n';
}

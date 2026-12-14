#include <iostream>
#include <vector>

int main() {
    std::vector<int> nums;
    nums.reserve(8);
    std::cout << "After reserve(8): size=" << nums.size()
              << ", capacity=" << nums.capacity() << '\n';

    for (int i = 1; i <= 5; ++i) nums.push_back(i * 10);
    std::cout << "After 5 pushes: size=" << nums.size()
              << ", at(2)=" << nums.at(2) << '\n';

    // 3x4 multiplication table stored as vector of vectors
    std::vector<std::vector<int>> grid(3, std::vector<int>(4, 0));
    for (std::size_t r = 0; r < grid.size(); ++r) {
        for (std::size_t c = 0; c < grid[r].size(); ++c) {
            grid[r][c] = static_cast<int>((r + 1) * (c + 1));
            std::cout << grid[r][c] << (c + 1 == grid[r].size() ? '\n' : ' ');
        }
    }
}

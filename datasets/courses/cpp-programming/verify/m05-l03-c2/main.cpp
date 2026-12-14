#include <iostream>
#include <string>
#include <vector>

std::string rle_encode(std::string_view s) {
    if (s.empty()) return {};
    std::string out;
    char cur = s[0];
    int count = 1;
    for (std::size_t i = 1; i < s.size(); ++i) {
        if (s[i] == cur) {
            ++count;
        } else {
            out += cur + std::to_string(count);
            cur = s[i];
            count = 1;
        }
    }
    out += cur + std::to_string(count);
    return out;
}

int main() {
    std::vector<std::vector<int>> m{{1, 2, 3}, {4, 5, 6}};
    std::vector<std::vector<int>> t(3, std::vector<int>(2, 0));
    for (std::size_t r = 0; r < m.size(); ++r) {
        for (std::size_t c = 0; c < m[r].size(); ++c) {
            t[c][r] = m[r][c];
        }
    }
    for (const auto& row : t) {
        std::cout << row[0] << ' ' << row[1] << '\n';
    }
    std::cout << "RLE: " << rle_encode("aaabbcdddd") << '\n';
}

#include <iostream>
#include <string>
#include <vector>

void swap_ints(int& a, int& b) {
    int tmp = a;
    a = b;
    b = tmp;
}

const std::string* find_first_long(const std::vector<std::string>& words, std::size_t min_len) {
    for (const std::string& w : words) {
        if (w.size() >= min_len) return &w;
    }
    return nullptr;
}

int main() {
    int x = 10, y = 25;
    int& alias = x;
    alias = 15;
    std::cout << "x=" << x << " y=" << y << '\n';
    swap_ints(x, y);
    std::cout << "after swap: x=" << x << " y=" << y << '\n';

    std::vector<std::string> items{"hi", "cpp", "systems", "ok"};
    if (const std::string* found = find_first_long(items, 5)) {
        std::cout << "found: " << *found << " (len " << found->size() << ")\n";
    }
    const std::string* missing = find_first_long(items, 20);
    std::cout << "missing is null: " << std::boolalpha << (missing == nullptr) << '\n';
}

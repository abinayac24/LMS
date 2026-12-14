#include <cctype>
#include <iostream>
#include <string>
#include <vector>

bool contains(const std::vector<int>& v, int target) {
    for (int x : v) {
        if (x == target) return true;
    }
    return false;
}

int main() {
    std::vector<int> raw{4, 2, 4, 7, 2, 9};
    std::vector<int> unique;
    for (int x : raw) {
        if (!contains(unique, x)) unique.push_back(x);
    }
    std::cout << "Unique:";
    for (int x : unique) std::cout << ' ' << x;
    std::cout << '\n';

    std::string text = "Modern C++20";
    int vowels = 0;
    for (unsigned char ch : text) {
        char low = static_cast<char>(std::tolower(ch));
        if (low == 'a' || low == 'e' || low == 'i' || low == 'o' || low == 'u') {
            ++vowels;
        }
    }
    std::cout << "Vowels: " << vowels << '\n';
}

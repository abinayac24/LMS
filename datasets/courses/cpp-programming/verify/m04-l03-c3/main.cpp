#include <iostream>
#include <string>
#include <utility>

void permute(std::string& s, std::size_t start) {
    if (start == s.size()) {
        std::cout << s << ' ';
        return;
    }
    for (std::size_t i = start; i < s.size(); ++i) {
        std::swap(s[start], s[i]);
        permute(s, start + 1);
        std::swap(s[start], s[i]);   // undo (backtrack)
    }
}

int main() {
    std::string s = "abc";
    permute(s, 0);
    std::cout << '\n';
}

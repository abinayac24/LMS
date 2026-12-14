#include <iostream>
#include <map>
#include <string>
#include <vector>

int main() {
    std::vector<int> v{10, 15, 20, 25, 30};
    // Manual erase loop returning next valid iterator
    for (auto it = v.begin(); it != v.end();) {
        if (*it % 10 != 0) it = v.erase(it);
        else ++it;
    }
    std::cout << "After manual erase:";
    for (auto rit = v.rbegin(); rit != v.rend(); ++rit) {
        std::cout << ' ' << *rit;
    }
    std::cout << '\n';

    std::map<std::string, int> scores{{"Ana", 92}, {"Ben", 45}, {"Cara", 81}, {"Dan", 50}};
    std::erase_if(scores, [](const auto& kv) { return kv.second < 60; });
    std::cout << "Passing students:";
    for (const auto& [name, sc] : scores) {
        std::cout << ' ' << name << '(' << sc << ')';
    }
    std::cout << '\n';
}

#include <iostream>
#include <map>
#include <queue>
#include <sstream>
#include <string>
#include <vector>

int main() {
    std::vector<std::string> lines{
        "cpp templates speed",
        "stl containers cpp",
        "speed and safety",
    };
    std::map<std::string, std::vector<int>> index;
    for (std::size_t i = 0; i < lines.size(); ++i) {
        std::istringstream iss(lines[i]);
        std::string word;
        while (iss >> word) index[word].push_back(static_cast<int>(i + 1));
    }
    std::cout << "cpp appears on lines:";
    for (int ln : index["cpp"]) std::cout << ' ' << ln;
    std::cout << '\n';

    std::priority_queue<int, std::vector<int>, std::greater<int>> top3;
    for (int x : {12, 99, 45, 7, 88, 63, 91}) {
        top3.push(x);
        if (top3.size() > 3) top3.pop();
    }
    std::cout << "Top 3:";
    while (!top3.empty()) { std::cout << ' ' << top3.top(); top3.pop(); }
    std::cout << '\n';

    std::map<int, std::string> events{{50, "boot"}, {120, "auth"}, {210, "sync"}, {300, "idle"}};
    std::cout << "Events in [100, 250]:";
    for (auto it = events.lower_bound(100); it != events.end() && it->first <= 250; ++it) {
        std::cout << ' ' << it->second;
    }
    std::cout << '\n';
}

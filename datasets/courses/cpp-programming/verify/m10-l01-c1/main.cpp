#include <iostream>
#include <map>
#include <queue>
#include <string>
#include <unordered_set>
#include <vector>

int main() {
    std::vector<std::string> words{"cpp", "stl", "cpp", "map", "stl", "cpp", "vector"};
    std::unordered_set<std::string> stopwords{"stl"};
    std::map<std::string, int> freq;

    for (const auto& w : words) {
        if (!stopwords.contains(w)) {
            ++freq[w];
        }
    }

    for (const auto& [word, count] : freq) {
        std::cout << word << ": " << count << '\n';
    }
    std::cout << "contains 'rust': " << std::boolalpha << freq.contains("rust") << '\n';

    // Max-heap by default; use std::greater<> for a min-heap
    std::priority_queue<int, std::vector<int>, std::greater<int>> min_pq;
    for (int x : {40, 10, 30, 20}) min_pq.push(x);
    std::cout << "min-heap order:";
    while (!min_pq.empty()) {
        std::cout << ' ' << min_pq.top();
        min_pq.pop();
    }
    std::cout << '\n';
}

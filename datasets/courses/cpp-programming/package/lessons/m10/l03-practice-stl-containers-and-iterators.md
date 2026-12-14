## Learning objectives

By the end of this practice lesson you will be able to:

- select optimal STL containers for deduplication, indexing, and priority scheduling,
- safely erase elements and perform range queries on sorted associative containers,
- diagnose `std::map::operator[]` accidental insertion and iterator invalidation bugs.

## Beginner

**B1. Unique sorted tags.** Insert `{"c++", "linux", "c++", "cmake", "linux"}` into a `std::set<std::string>` and print them in alphabetical order.

## Intermediate

**I1. Inverted index.** Build a `std::map<std::string, std::vector<int>>` mapping each word to the 1-based line numbers where it appears across 3 lines of text.

**I2. Top-K scores with min-heap.** Using `std::priority_queue<int, std::vector<int>, std::greater<int>>`, find the 3 largest values in `{12, 99, 45, 7, 88, 63, 91}` in $O(N \log K)$ time.

## Advanced

**A1. Range lookup with `lower_bound`.** Store timestamped events in `std::map<int, std::string>` and print all events whose timestamp falls in `[100, 250]`.

## Debugging exercise

```cpp
std::vector<int> v{1, 2, 3, 4};
for (auto it = v.begin(); it != v.end(); ++it) {
    if (*it == 2) v.push_back(99); // BUG: reallocation invalidates `it` and `end()`!
}
```

**What is wrong?** `push_back` inside the loop may reallocate `v`'s internal buffer, leaving `it` pointing to freed memory (undefined behaviour). Collect additions separately or reserve enough capacity beforehand and iterate by index.

## Real-world scenario: LRU-style alert deduplication

Log aggregators track recently seen alert fingerprints in an `unordered_set` for $O(1)$ suppression and emit periodic summaries ordered by severity using a `priority_queue`. Pairing `std::map::lower_bound` with time-bucketed events enables fast slice queries for monitoring dashboards.

## Self-check extension

Modify the inverted index example to deduplicate repeated line numbers per word (hint: store `std::set<int>` instead of `std::vector<int>` as the map value).

#### Example: I1/I2/A1 solutions: inverted index, top-K min-heap, lower_bound range

```cpp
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
```

Expected output:

```text
cpp appears on lines: 1 2
Top 3: 88 91 99
Events in [100, 250]: auth sync
```

Keeping the min-heap bounded to size 3 pops the smallest candidate whenever size exceeds 3, leaving `{88, 91, 99}`. `lower_bound(100)` jumps straight to the first key >= 100.

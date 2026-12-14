## Learning objectives

By the end of this lesson you will be able to:

- choose the right STL container (`vector`, `deque`, `list`, `set`, `unordered_set`, `map`, `unordered_map`, `priority_queue`) for a problem,
- insert, look up, and iterate safely using `.contains()` (C++20), `.find()`, and `.emplace()`,
- avoid accidental default-insertion when reading a `std::map` or `std::unordered_map` with `operator[]`,
- compare $O(\log N)$ ordered tree containers vs $O(1)$ average hash containers.

## Choosing the right STL container

| Container | Ordering | Lookup | Insert/Erase | Best for |
|---|---|---|---|---|
| `std::vector` | Insertion order | $O(N)$ (or $O(\log N)$ sorted) | $O(1)$ amortized back | Default sequence; cache-friendly iteration |
| `std::deque` | Insertion order | $O(1)$ index | $O(1)$ front and back | Sliding windows, double-ended queues |
| `std::map` / `std::set` | Sorted by `<` | $O(\log N)$ | $O(\log N)$ | Range queries (`lower_bound`), sorted keys |
| `std::unordered_map` / `std::unordered_set` | Unordered (hash) | $O(1)$ avg | $O(1)$ avg | Fast frequency tables, deduplication, caches |
| `std::priority_queue` | Max-heap (top = largest) | $O(1)$ top | $O(\log N)$ | Task schedulers, Dijkstra, top-K |

## Map lookup pitfall: operator[] vs find / contains

Writing `if (counts["ghost"] == 0)` on a `std::map<std::string, int>` **inserts** `"ghost" -> 0` if it was missing! Use `counts.contains("ghost")` (C++20) or `auto it = counts.find("ghost"); if (it != counts.end())` for read-only lookups, and use `counts[word]++` only when insertion-on-miss is intentionally desired (such as counting frequencies).

## Real-world application

Search engines, compilers, and task schedulers combine `unordered_map` symbol tables, `set` deduplication, and `priority_queue` job heaps every day. Choosing the right structure up front often turns an $O(N^2)$ bottleneck into $O(N \log N)$ or $O(N)$ without tricky low-level optimization.

#### Example: Frequency counter with map, unordered_set and priority_queue

```cpp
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
```

Expected output:

```text
cpp: 3
map: 1
vector: 1
contains 'rust': false
min-heap order: 10 20 30 40
```

`std::map` prints keys in alphabetical order (`cpp`, `map`, `vector`). `stopwords.contains(w)` uses C++20 membership lookup, and `std::priority_queue` with `std::greater<int>` yields elements from smallest to largest.

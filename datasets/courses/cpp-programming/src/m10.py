from h import L, C, Q, A, M
from links import links

containers = L("STL Containers: Associative Maps, Sets and Adapters", 50, r"""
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
""", code=[
    C("Frequency counter with map, unordered_set and priority_queue", r"""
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
""", r"""
cpp: 3
map: 1
vector: 1
contains 'rust': false
min-heap order: 10 20 30 40
""", "`std::map` prints keys in alphabetical order (`cpp`, `map`, `vector`). `stopwords.contains(w)` uses C++20 membership lookup, and `std::priority_queue` with `std::greater<int>` yields elements from smallest to largest."),
], links=links("containers", "map", "unordered_map", "set", "pq"))

iterators = L("Iterators and Iterator Invalidation", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how iterators decouple containers from algorithms using half-open ranges `[begin, end)`,
- distinguish input, forward, bidirectional, and random-access iterators,
- erase elements safely while iterating without invalidating the loop iterator,
- recognise operations that invalidate `vector` vs `map` iterators.

## Half-open ranges `[begin, end)`

Every STL container exposes `.begin()` (pointing to the first element) and `.end()` (pointing **one past** the last element). When a container is empty, `begin() == end()`. Random-access iterators (`vector`, `deque`, `array`) support `it + 3` and `it2 - it1`; bidirectional iterators (`list`, `map`, `set`) only support `++it` and `--it`.

## Iterator invalidation rules

- **`std::vector`**: `push_back` that triggers reallocation invalidates **all** iterators, pointers, and references into the vector. `erase(it)` invalidates `it` and everything after it, returning the next valid iterator (`it = v.erase(it);`).
- **`std::map` / `std::set` / `std::list`**: inserting does NOT invalidate existing iterators, and erasing only invalidates the erased element's iterator.

## Real-world application and common mistakes

Never erase from a container inside a range-based `for (int x : v)` loop! Range-for caches `.end()` at the start of the loop, so erasing elements invalidates the hidden loop iterators and leads to crashes or skipped elements. For removing matching elements cleanly in C++20, prefer `std::erase_if(container, predicate)` (works on `vector`, `map`, `set`, `string`, `deque`). When you only need to traverse without mutating, prefer `const auto&` or `cbegin()`/`cend()` so accidental writes fail to compile. Also remember that `std::vector::clear()` reduces `size()` to zero while preserving `capacity()`, whereas calling `shrink_to_fit()` requests returning excess heap memory to the allocator.
""", code=[
    C("Iterator navigation, reverse iterators and safe C++20 erase_if", r"""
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
""", r"""
After manual erase: 30 20 10
Passing students: Ana(92) Cara(81)
""", "`v.erase(it)` returns the iterator to the element following the removed one. `rbegin()`/`rend()` iterate backward, and C++20 `std::erase_if` removes failing entries from `std::map` in one line."),
], links=links("iterator", "list"))

practice = L("Practice: STL Containers and Iterators", 55, r"""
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
""", code=[
    C("I1/I2/A1 solutions: inverted index, top-K min-heap, lower_bound range", r"""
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
""", r"""
cpp appears on lines: 1 2
Top 3: 88 91 99
Events in [100, 250]: auth sync
""", "Keeping the min-heap bounded to size 3 pops the smallest candidate whenever size exceeds 3, leaving `{88, 91, 99}`. `lower_bound(100)` jumps straight to the first key >= 100."),
])

quiz = L("Quiz: STL Containers and Iterators", 20, r"""
## Learning objectives

- Check your knowledge of STL container time complexities, lookups, and iterator invalidation.
""", quiz=[
    Q("mcq", "Which container gives $O(1)$ average lookup by key without maintaining sorted key order?", 2,
      "`std::unordered_map` uses a hash table for $O(1)$ average lookup; `std::map` uses a balanced binary tree ($O(\\log N)$).",
      options=["std::vector", "std::map", "std::unordered_map", "std::list"]),
    Q("mcq", "What happens when you evaluate `m[\"missing\"]` on a non-const `std::map<std::string, int>`?", 1,
      "`operator[]` inserts a default-initialized entry (`0`) for `\"missing\"` if the key does not exist.",
      options=["It throws std::out_of_range", "It inserts \"missing\" -> 0 into the map", "It returns -1", "It fails to compile"]),
    Q("truefalse", "Inserting a new key into a `std::map` invalidates iterators to existing elements.", False,
      "Node-based associative containers (`std::map`, `std::set`) keep existing iterators and references valid across insertions."),
    Q("fill", "Which C++20 function removes elements matching a predicate from `vector`, `map`, or `set` without writing a manual erase loop?", "std::erase_if",
      "`std::erase_if(container, pred)` safely handles container-specific erasure semantics."),
    Q("short", "Why is `std::vector` usually faster than `std::list` even when inserting/removing in small collections?",
      "Contiguous memory in `std::vector` gives far better CPU cache locality and avoids per-node heap allocations.",
      "Modern CPUs prefetch contiguous cache lines much faster than chasing linked-list pointers."),
    Q("mcq", "What does `std::map::lower_bound(k)` return?", 1,
      "`lower_bound(k)` returns an iterator to the first element whose key is not less than `k` (`key >= k`), or `end()` if none exists.",
      options=["The largest element strictly less than k", "The first element with key >= k", "The exact element equal to k or nullptr", "The last element in the map"]),
])

assignment = L("Assignment: Task Scheduler & Word Analytics", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- combine `std::priority_queue`, `std::unordered_map`, and `std::map` in a clean multi-feature program,
- define custom ordering comparators for user-defined structs inside a priority queue,
- produce deterministic sorted summary output without mutating lookups.

## Design and edge-case notes

Read a batch of tasks (`priority` + `name`) into a priority queue where higher priority executes first (tie-break alphabetically by `name` so output is completely deterministic!). After executing all tasks, aggregate tag counts across tasks using `std::unordered_map`, filter out zero-count or ignored tags, and print the final counts sorted alphabetically using a `std::map`.
""", assignment=A(
    "Task Scheduler & Word Analytics",
    r"""
Implement a priority task scheduler with deterministic tie-breaking (`Task{int priority; std::string name; std::string tag;}`) and summarize executed task counts per tag in alphabetical order.
""",
    [
        "Define `struct Task` and a custom comparator ordering higher `priority` first, then lexicographically smaller `name` on ties.",
        "Use `std::priority_queue<Task, std::vector<Task>, TaskOrder>` to pop and print tasks in execution order.",
        "Track completed task counts per `tag` in `std::unordered_map<std::string, int>`.",
        "Remove any tag in an ignore set (`\"internal\"`) using `std::erase_if` (or skip before printing) and print remaining tag totals sorted alphabetically.",
        "Use `.contains()` for membership checks so no accidental map insertions occur.",
    ],
    [("Custom priority_queue comparator with tie-break", 30), ("Deterministic task execution loop", 20),
     ("Hash-map aggregation and filtering", 25), ("Alphabetical summary output", 15),
     ("Zero compiler warnings", 10)],
    ["Remember `std::priority_queue` puts the *largest* item on `top()` according to the comparator, so `lhs < rhs` returns `true` when `lhs` has *lower* priority than `rhs`!"],
    C("Task scheduler reference solution", r"""
#include <iostream>
#include <map>
#include <queue>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

struct Task {
    int priority;
    std::string name;
    std::string tag;
};

struct TaskOrder {
    bool operator()(const Task& a, const Task& b) const {
        if (a.priority != b.priority) return a.priority < b.priority; // higher priority first
        return a.name > b.name; // smaller name first on tie
    }
};

int main() {
    std::vector<Task> incoming{
        {2, "backup_db", "ops"},
        {5, "fix_crash", "backend"},
        {5, "alert_oncall", "ops"},
        {3, "sync_metrics", "internal"},
        {1, "cleanup_logs", "ops"},
        {3, "patch_api", "backend"},
    };

    std::priority_queue<Task, std::vector<Task>, TaskOrder> pq(incoming.begin(), incoming.end());
    std::unordered_map<std::string, int> tag_counts;
    std::unordered_set<std::string> ignored{"internal"};

    std::cout << "Execution order:\n";
    while (!pq.empty()) {
        Task t = pq.top();
        pq.pop();
        std::cout << "  [P" << t.priority << "] " << t.name << " (" << t.tag << ")\n";
        if (!ignored.contains(t.tag)) {
            ++tag_counts[t.tag];
        }
    }

    std::map<std::string, int> sorted_counts(tag_counts.begin(), tag_counts.end());
    std::cout << "Tag totals:\n";
    for (const auto& [tag, cnt] : sorted_counts) {
        std::cout << "  " << tag << ": " << cnt << '\n';
    }
}
""", r"""
Execution order:
  [P5] alert_oncall (ops)
  [P5] fix_crash (backend)
  [P3] patch_api (backend)
  [P3] sync_metrics (internal)
  [P2] backup_db (ops)
  [P1] cleanup_logs (ops)
Tag totals:
  backend: 2
  ops: 3
""", "Executes highest-priority tasks first (`alert_oncall` before `fix_crash` on tie), ignores `internal`, and prints sorted tag totals."),
))

MODULE = M("STL Containers and Iterators",
           "Sequence, associative and unordered STL containers, priority queues, iterators and invalidation rules.",
           [containers, iterators], [practice], [quiz, assignment])

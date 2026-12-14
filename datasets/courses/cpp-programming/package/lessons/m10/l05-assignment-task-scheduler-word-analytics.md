## Learning objectives

By the end of this assignment you will be able to:

- combine `std::priority_queue`, `std::unordered_map`, and `std::map` in a clean multi-feature program,
- define custom ordering comparators for user-defined structs inside a priority queue,
- produce deterministic sorted summary output without mutating lookups.

## Design and edge-case notes

Read a batch of tasks (`priority` + `name`) into a priority queue where higher priority executes first (tie-break alphabetically by `name` so output is completely deterministic!). After executing all tasks, aggregate tag counts across tasks using `std::unordered_map`, filter out zero-count or ignored tags, and print the final counts sorted alphabetically using a `std::map`.

## Assignment: Task Scheduler & Word Analytics

Implement a priority task scheduler with deterministic tie-breaking (`Task{int priority; std::string name; std::string tag;}`) and summarize executed task counts per tag in alphabetical order.

### Requirements

1. Define `struct Task` and a custom comparator ordering higher `priority` first, then lexicographically smaller `name` on ties.
2. Use `std::priority_queue<Task, std::vector<Task>, TaskOrder>` to pop and print tasks in execution order.
3. Track completed task counts per `tag` in `std::unordered_map<std::string, int>`.
4. Remove any tag in an ignore set (`"internal"`) using `std::erase_if` (or skip before printing) and print remaining tag totals sorted alphabetically.
5. Use `.contains()` for membership checks so no accidental map insertions occur.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Custom priority_queue comparator with tie-break | 30 |
| Deterministic task execution loop | 20 |
| Hash-map aggregation and filtering | 25 |
| Alphabetical summary output | 15 |
| Zero compiler warnings | 10 |

### Hints

- Remember `std::priority_queue` puts the *largest* item on `top()` according to the comparator, so `lhs < rhs` returns `true` when `lhs` has *lower* priority than `rhs`!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Task scheduler reference solution

```cpp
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
```

Expected output:

```text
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
```

Executes highest-priority tasks first (`alert_oncall` before `fix_crash` on tie), ignores `internal`, and prints sorted tag totals.

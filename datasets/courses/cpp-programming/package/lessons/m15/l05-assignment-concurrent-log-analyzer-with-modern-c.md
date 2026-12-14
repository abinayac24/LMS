## Learning objectives

By the end of this assignment you will be able to:

- combine `std::optional`, `std::variant`, C++20 `std::views`, and `std::async` in one cohesive application,
- process independent partitions concurrently without shared mutable data races,
- merge worker summaries deterministically on the main thread.

## Design and edge-case notes

Avoid sharing a single mutable map across worker threads under a coarse lock; instead, let each `std::async` worker process its own slice of log lines, parse each line into `std::optional<ParsedLog>` (skipping malformed lines safely), return a local summary struct via `std::future`, and merge the worker summaries sequentially on the main thread. Use `std::views` to extract and print the top filtered error codes cleanly.

## Assignment: Concurrent Log Analyzer

Build a concurrent log-batch analyzer that splits raw log entries across 2 `std::async` workers, parses valid `[LEVEL] code message` entries into `std::optional<LogEntry>`, counts severities per worker, merges results deterministically, and filters critical codes via C++20 `std::views`.

### Requirements

1. Write `std::optional<LogEntry> parse_log(std::string_view line)` returning `std::nullopt` on malformed entries.
2. Represent log severity with `enum class Level { Info, Warn, Error };` and store counts in a `WorkerStats` struct.
3. Launch 2 `std::async(std::launch::async, ...)` tasks on disjoint slices of the log vector.
4. Merge the returned `WorkerStats` on the main thread (zero locks needed because workers share no mutable state!).
5. Use `std::views::filter` to print unique error codes >= 500.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| std::optional safe parser | 25 |
| Data-race-free parallel async workers | 30 |
| Deterministic merge of worker stats | 20 |
| C++20 ranges filtering | 15 |
| Zero compiler warnings | 10 |

### Hints

- Splitting work into independent per-worker results merged at the end (map-reduce style) eliminates lock contention entirely.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Concurrent log analyzer reference solution

```cpp
#include <algorithm>
#include <future>
#include <iostream>
#include <map>
#include <optional>
#include <ranges>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

enum class Level { Info, Warn, Error };

struct LogEntry {
    Level level;
    int code;
};

struct WorkerStats {
    int info = 0;
    int warn = 0;
    int error = 0;
    int malformed = 0;
    std::vector<int> error_codes;
};

std::optional<LogEntry> parse_log(std::string_view line) {
    std::istringstream iss{std::string(line)};
    std::string tag;
    int code = 0;
    if (!(iss >> tag >> code)) return std::nullopt;
    if (tag == "[INFO]") return LogEntry{Level::Info, code};
    if (tag == "[WARN]") return LogEntry{Level::Warn, code};
    if (tag == "[ERROR]") return LogEntry{Level::Error, code};
    return std::nullopt;
}

WorkerStats process_slice(const std::vector<std::string>& logs, std::size_t beg, std::size_t end) {
    WorkerStats st;
    for (std::size_t i = beg; i < end; ++i) {
        auto parsed = parse_log(logs[i]);
        if (!parsed) {
            ++st.malformed;
            continue;
        }
        switch (parsed->level) {
            case Level::Info: ++st.info; break;
            case Level::Warn: ++st.warn; break;
            case Level::Error:
                ++st.error;
                st.error_codes.push_back(parsed->code);
                break;
        }
    }
    return st;
}

int main() {
    std::vector<std::string> logs{
        "[INFO] 200 ok",
        "[WARN] 429 rate_limit",
        "[ERROR] 503 db_down",
        "corrupted_line",
        "[ERROR] 404 not_found",
        "[INFO] 201 created",
        "[ERROR] 500 panic",
        "[ERROR] 503 timeout",
    };

    std::size_t mid = logs.size() / 2;
    auto f1 = std::async(std::launch::async, process_slice, std::cref(logs), 0, mid);
    auto f2 = std::async(std::launch::async, process_slice, std::cref(logs), mid, logs.size());

    WorkerStats s1 = f1.get();
    WorkerStats s2 = f2.get();

    int total_err = s1.error + s2.error;
    std::vector<int> all_codes = std::move(s1.error_codes);
    all_codes.insert(all_codes.end(), s2.error_codes.begin(), s2.error_codes.end());
    std::sort(all_codes.begin(), all_codes.end());
    all_codes.erase(std::unique(all_codes.begin(), all_codes.end()), all_codes.end());

    std::cout << "Info=" << (s1.info + s2.info)
              << " Warn=" << (s1.warn + s2.warn)
              << " Error=" << total_err
              << " Malformed=" << (s1.malformed + s2.malformed) << '\n';

    std::cout << "Critical 5xx codes:";
    for (int c : all_codes | std::views::filter([](int x) { return x >= 500; })) {
        std::cout << ' ' << c;
    }
    std::cout << '\n';
}
```

Expected output:

```text
Info=2 Warn=1 Error=4 Malformed=1
Critical 5xx codes: 500 503
```

Map-reduce style `std::async` workers avoid shared locks completely, and `std::views::filter` prints unique 5xx codes.

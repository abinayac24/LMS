from h import L, C, Q, A, M
from links import links

modern = L("Modern C++17/20: structured bindings, optional, variant and ranges", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- simplify declarations with `auto` and structured bindings (`auto [key, val] = ...`),
- model "value or nothing" cleanly with `std::optional<T>` instead of sentinel `-1` or `nullptr`,
- model closed sum types safely with `std::variant` and `std::visit`,
- compose readable lazy data pipelines with C++20 `<ranges>` (`std::views::filter`, `transform`, `take`).

## Expressive vocabulary types

Modern C++ replaces error-prone conventions (magic `-1` return codes, raw `union`s without tags) with type-safe vocabulary types:
- **`std::optional<T>`** (`<optional>`): represents either a `T` or `std::nullopt`. Check `if (opt)` or call `opt.value_or(default_val)`.
- **`std::variant<Ts...>`** (`<variant>`): a type-safe tagged union holding exactly one of the listed types at any time. Inspect it with `std::holds_alternative` or `std::visit`.
- **`std::ranges` and `std::views`** (`<ranges>`, C++20): pipe views with `|` without allocating intermediate `std::vector`s!

## Real-world application and common mistakes

Configuration loaders, parser combinators, and compilers use `std::optional` for lookups that may miss, `std::variant` for AST node payloads or JSON values without heap allocation, and `std::ranges` pipelines to express data filtering cleanly in one pass.

- Dereferencing an empty `std::optional` with `*opt` without checking `if (opt)` first (undefined behaviour; use `.value()` if you want an exception or `.value_or(...)`).
- Using `auto` where the type becomes misleading or makes an unintended copy (prefer `const auto&` in range loops over heavy objects).
- Creating a `std::views` pipeline over a temporary container (`get_vec() | std::views::filter(...)`) and storing the view after the temporary dies — views borrow from their underlying range and do not own elements.
""", code=[
    C("Structured bindings, optional, variant and C++20 ranges", r"""
#include <iostream>
#include <optional>
#include <ranges>
#include <string>
#include <variant>
#include <vector>

std::optional<int> parse_positive(const std::string& s) {
    try {
        std::size_t pos = 0;
        int v = std::stoi(s, &pos);
        if (pos == s.size() && v > 0) return v;
    } catch (...) {}
    return std::nullopt;
}

using Event = std::variant<int, std::string>;

int main() {
    for (const char* raw : {"42", "-5", "abc"}) {
        auto res = parse_positive(raw);
        std::cout << raw << " -> " << (res ? std::to_string(*res) : "none") << '\n';
    }

    std::vector<Event> events{200, std::string("connected"), 404};
    for (const auto& ev : events) {
        std::visit([](const auto& x) { std::cout << "event: " << x << '\n'; }, ev);
    }

    std::vector<int> nums{1, 2, 3, 4, 5, 6, 7, 8};
    auto view = nums
              | std::views::filter([](int n) { return n % 2 == 0; })
              | std::views::transform([](int n) { return n * 10; })
              | std::views::take(3);

    std::cout << "Ranges pipeline:";
    for (int v : view) std::cout << ' ' << v;
    std::cout << '\n';
}
""", r"""
42 -> 42
-5 -> none
abc -> none
event: 200
event: connected
event: 404
Ranges pipeline: 20 40 60
""", "`std::views::filter | transform | take` evaluates lazily with zero intermediate vectors, producing `20 40 60`."),
], links=links("auto", "sbinding", "optional", "variant", "ranges", "cpp20"))

concurrency = L("Concurrency: Threads, Mutexes, Atomics and Async", 55, r"""
## Learning objectives

By the end of this lesson you will be able to:

- launch and join threads with `std::thread` and C++20 `std::jthread` (auto-joining RAII thread),
- prevent data races by protecting shared mutable state with `std::mutex` and `std::scoped_lock`,
- perform lock-free counter updates with `std::atomic<T>`,
- run parallel computations and retrieve results (or exceptions) via `std::async` and `std::future`.

## Data races and mutual exclusion

A **data race** occurs when two threads access the same memory location concurrently, at least one write occurs, and there is no synchronization. In C++, a data race is **undefined behaviour** (not merely a slightly wrong number!).

Protect shared state with a `std::mutex` wrapped in RAII `std::lock_guard` or `std::scoped_lock` (which locks multiple mutexes without deadlock). Never call `.lock()` and `.unlock()` manually — an early return or exception would leave the mutex locked forever.

## Async tasks and atomics

When you just want to compute a value on a background thread and collect the result, `auto fut = std::async(std::launch::async, fn, args...);` returns a `std::future` whose `.get()` waits for completion and rethrows any exception from the worker thread. For simple counters or flags, `std::atomic<int>` provides thread-safe increments without mutex overhead.

## Real-world application and common mistakes

Web servers, image/video encoders, and build systems parallelize independent work across CPU cores using thread pools and `std::async`. Always remember to `.join()` (or `.detach()`, or use `std::jthread`) before a `std::thread` object is destroyed — destroying a joinable `std::thread` calls `std::terminate()` and crashes the program!
""", code=[
    C("jthread, scoped_lock, atomic and std::async", r"""
#include <atomic>
#include <future>
#include <iostream>
#include <mutex>
#include <numeric>
#include <thread>
#include <vector>

int main() {
    std::mutex mtx;
    int protected_sum = 0;
    std::atomic<int> atomic_count{0};

    {
        std::vector<std::jthread> workers;
        for (int t = 0; t < 4; ++t) {
            workers.emplace_back([&, t]() {
                for (int i = 0; i < 100; ++i) {
                    atomic_count.fetch_add(1, std::memory_order_relaxed);
                }
                std::scoped_lock lock(mtx);
                protected_sum += (t + 1) * 10;
            });
        }
    } // all jthreads join automatically on scope exit!

    std::cout << "atomic_count=" << atomic_count.load()
              << " protected_sum=" << protected_sum << '\n';

    auto f1 = std::async(std::launch::async, [] { return 6 * 7; });
    auto f2 = std::async(std::launch::async, [] { return 100 + 23; });
    std::cout << "async results: " << f1.get() << ", " << f2.get() << '\n';
}
""", r"""
atomic_count=400 protected_sum=100
async results: 42, 123
""", "`std::jthread` (C++20) joins automatically in its destructor, preventing accidental `std::terminate`. `std::scoped_lock` synchronizes writes to `protected_sum`, and `std::async` collects values cleanly via `std::future::get()`."),
], links=links("thread", "mutex", "async", "v:conc"))

practice = L("Practice: Modern C++ and Concurrency", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- replace nullable pointers/sentinel codes with `std::optional` and `std::variant`,
- build lazy C++20 `std::views` pipelines,
- parallelize independent workloads safely with `std::async` and `std::mutex`.

## Beginner

**B1. Safe lookup with `std::optional`.** Write `std::optional<double> find_rate(std::string_view currency)` supporting `"USD"`, `"EUR"`, `"INR"` and returning `std::nullopt` otherwise.

## Intermediate

**I1. Variant command dispatcher.** Define `struct Add{int v;}; struct Mul{int v;}; using Cmd = std::variant<Add, Mul>;` and apply a sequence of commands to an accumulator using `std::visit`.

**I2. C++20 ranges top-3 odd squares.** Use `std::views::filter`, `std::views::transform`, and `std::views::take(3)` on `{1..10}`.

## Advanced

**A1. Parallel chunk sum with `std::async`.** Split a vector of 10,000 integers into 4 chunks, launch 4 `std::async(std::launch::async, ...)` tasks, and sum their futures.

## Debugging exercise

```cpp
std::mutex m;
void bad_work(bool fail) {
    m.lock();
    if (fail) return; // BUG: returns while holding mutex!
    m.unlock();
}
```

**What is wrong?** Returning early (or throwing an exception) leaves `m` locked forever, deadlocking every other thread that tries to acquire `m`. Replace manual `lock()`/`unlock()` with `std::scoped_lock lock(m);`.

## Real-world scenario: parallel batch validator

Document and image processors partition incoming batches across worker tasks with `std::async`, using an `std::atomic<int>` progress counter and a mutex-guarded error vector. Preferring immutable inputs and disjoint result structs avoids lock contention altogether.

## Self-check extension

Add `std::views::filter` and `std::views::transform` from exercise I2 into the practice program to print the first three squared odd integers (`1, 9, 25`). Also experiment with changing the number of `std::async` chunks to match `std::thread::hardware_concurrency()` (falling back to 2 if it returns 0).
""", code=[
    C("B1/I1/A1 solutions: optional, variant visitor and parallel async sum", r"""
#include <future>
#include <iostream>
#include <numeric>
#include <optional>
#include <string_view>
#include <variant>
#include <vector>

std::optional<double> find_rate(std::string_view code) {
    if (code == "USD") return 1.0;
    if (code == "EUR") return 0.92;
    if (code == "INR") return 83.5;
    return std::nullopt;
}

struct Add { int v; };
struct Mul { int v; };
using Cmd = std::variant<Add, Mul>;

int main() {
    std::cout << "EUR=" << find_rate("EUR").value_or(0.0)
              << " XYZ=" << find_rate("XYZ").value_or(-1.0) << '\n';

    int acc = 10;
    for (const Cmd& c : {Cmd{Add{5}}, Cmd{Mul{3}}, Cmd{Add{2}}}) {
        std::visit([&acc](const auto& op) {
            using T = std::decay_t<decltype(op)>;
            if constexpr (std::is_same_v<T, Add>) acc += op.v;
            else acc *= op.v;
        }, c);
    }
    std::cout << "Visitor result: " << acc << '\n';

    std::vector<int> data(10000);
    std::iota(data.begin(), data.end(), 1);
    std::vector<std::future<long long>> futs;
    std::size_t chunk = data.size() / 4;
    for (std::size_t i = 0; i < 4; ++i) {
        auto beg = data.begin() + static_cast<std::ptrdiff_t>(i * chunk);
        auto end = (i == 3) ? data.end() : beg + static_cast<std::ptrdiff_t>(chunk);
        futs.push_back(std::async(std::launch::async, [beg, end] {
            return std::accumulate(beg, end, 0LL);
        }));
    }
    long long total = 0;
    for (auto& f : futs) total += f.get();
    std::cout << "Parallel sum 1..10000 = " << total << '\n';
}
""", r"""
EUR=0.92 XYZ=-1
Visitor result: 47
Parallel sum 1..10000 = 50005000
""", "`if constexpr` inside the generic `std::visit` lambda dispatches `Add` vs `Mul` at compile time. Four `std::async` futures sum disjoint slices in parallel (`50005000`)."),
])

quiz = L("Quiz: Modern C++ and Concurrency", 20, r"""
## Learning objectives

- Check your understanding of `optional`, `variant`, C++20 `ranges`, `jthread`, `scoped_lock`, `atomic`, and `async`.
""", quiz=[
    Q("mcq", "What happens if a joinable `std::thread` goes out of scope without `.join()` or `.detach()`?", 2,
      "`std::thread::~thread()` calls `std::terminate()` if the thread is still joinable; C++20 `std::jthread` joins automatically instead.",
      options=["It joins automatically", "It detaches silently", "std::terminate() is called and the program aborts", "The compiler refuses to compile"]),
    Q("mcq", "Which standard type safely models a value that may either exist or be absent without pointers or magic `-1` sentinels?", 1,
      "`std::optional<T>` represents an optional value explicitly and avoids heap allocation.",
      options=["std::variant<T>", "std::optional<T>", "std::weak_ptr<T>", "std::future<T>"]),
    Q("truefalse", "C++20 `std::views::filter` allocates a brand-new `std::vector` before passing elements to the next pipe stage.", False,
      "Range views are lazy adapters: elements are filtered and transformed on demand during iteration with no temporary container allocation."),
    Q("fill", "Which RAII lock wrapper introduced in C++17 can safely lock one or more mutexes at once without deadlock?", "std::scoped_lock",
      "`std::scoped_lock` acquires all passed mutexes safely using a deadlock-avoidance algorithm and unlocks them on scope exit."),
    Q("short", "Why is `std::atomic<int>` preferred over a plain `int` when two threads increment a shared counter without a mutex?",
      "Concurrent unsynchronized writes to a plain `int` are a data race (undefined behaviour), whereas `std::atomic<int>` guarantees race-free atomic updates.",
      "Atomics provide hardware-level synchronization for simple counters and flags."),
])

assignment = L("Assignment: Concurrent Log Analyzer with Modern C++", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- combine `std::optional`, `std::variant`, C++20 `std::views`, and `std::async` in one cohesive application,
- process independent partitions concurrently without shared mutable data races,
- merge worker summaries deterministically on the main thread.

## Design and edge-case notes

Avoid sharing a single mutable map across worker threads under a coarse lock; instead, let each `std::async` worker process its own slice of log lines, parse each line into `std::optional<ParsedLog>` (skipping malformed lines safely), return a local summary struct via `std::future`, and merge the worker summaries sequentially on the main thread. Use `std::views` to extract and print the top filtered error codes cleanly.
""", assignment=A(
    "Concurrent Log Analyzer",
    r"""
Build a concurrent log-batch analyzer that splits raw log entries across 2 `std::async` workers, parses valid `[LEVEL] code message` entries into `std::optional<LogEntry>`, counts severities per worker, merges results deterministically, and filters critical codes via C++20 `std::views`.
""",
    [
        "Write `std::optional<LogEntry> parse_log(std::string_view line)` returning `std::nullopt` on malformed entries.",
        "Represent log severity with `enum class Level { Info, Warn, Error };` and store counts in a `WorkerStats` struct.",
        "Launch 2 `std::async(std::launch::async, ...)` tasks on disjoint slices of the log vector.",
        "Merge the returned `WorkerStats` on the main thread (zero locks needed because workers share no mutable state!).",
        "Use `std::views::filter` to print unique error codes >= 500.",
    ],
    [("std::optional safe parser", 25), ("Data-race-free parallel async workers", 30),
     ("Deterministic merge of worker stats", 20), ("C++20 ranges filtering", 15),
     ("Zero compiler warnings", 10)],
    ["Splitting work into independent per-worker results merged at the end (map-reduce style) eliminates lock contention entirely."],
    C("Concurrent log analyzer reference solution", r"""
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
""", r"""
Info=2 Warn=1 Error=4 Malformed=1
Critical 5xx codes: 500 503
""", "Map-reduce style `std::async` workers avoid shared locks completely, and `std::views::filter` prints unique 5xx codes."),
))

MODULE = M("Modern C++ (C++17/20) and Concurrency",
           "Structured bindings, optional, variant, C++20 ranges, jthread, mutexes, atomics and std::async.",
           [modern, concurrency], [practice], [quiz, assignment])

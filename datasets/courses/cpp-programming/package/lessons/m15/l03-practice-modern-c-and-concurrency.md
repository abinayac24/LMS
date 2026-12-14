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

#### Example: B1/I1/A1 solutions: optional, variant visitor and parallel async sum

```cpp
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
```

Expected output:

```text
EUR=0.92 XYZ=-1
Visitor result: 47
Parallel sum 1..10000 = 50005000
```

`if constexpr` inside the generic `std::visit` lambda dispatches `Add` vs `Mul` at compile time. Four `std::async` futures sum disjoint slices in parallel (`50005000`).

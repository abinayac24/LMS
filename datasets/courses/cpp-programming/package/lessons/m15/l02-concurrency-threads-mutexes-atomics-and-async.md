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

#### Example: jthread, scoped_lock, atomic and std::async

```cpp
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
```

Expected output:

```text
atomic_count=400 protected_sum=100
async results: 42, 123
```

`std::jthread` (C++20) joins automatically in its destructor, preventing accidental `std::terminate`. `std::scoped_lock` synchronizes writes to `protected_sum`, and `std::async` collects values cleanly via `std::future::get()`.

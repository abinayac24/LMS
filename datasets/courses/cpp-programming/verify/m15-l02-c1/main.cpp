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

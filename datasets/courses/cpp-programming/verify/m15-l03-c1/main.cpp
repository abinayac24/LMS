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

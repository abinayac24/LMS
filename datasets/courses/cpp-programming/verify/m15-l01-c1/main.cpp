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

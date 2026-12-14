#include <algorithm>
#include <functional>
#include <iostream>
#include <string>
#include <vector>

int main() {
    int threshold = 5;
    std::vector<std::string> names{"Ada", "Bjarne", "Grace", "Linus", "Ken"};

    auto long_count = std::count_if(names.begin(), names.end(),
                                    [threshold](const std::string& s) {
                                        return static_cast<int>(s.size()) >= threshold;
                                    });
    std::cout << "Names >= " << threshold << " chars: " << long_count << '\n';

    // Generic lambda (C++14) + mutable init-capture
    auto make_counter = [n = 0]() mutable { return ++n; };
    std::cout << "Counter: " << make_counter() << ' ' << make_counter() << ' ' << make_counter() << '\n';

    // Storing callables in std::function
    std::vector<std::function<int(int)>> pipeline{
        [](int x) { return x + 10; },
        [](int x) { return x * 2; },
    };
    int val = 5;
    for (const auto& fn : pipeline) val = fn(val);
    std::cout << "Pipeline result: " << val << '\n';
}

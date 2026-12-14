#include <algorithm>
#include <iostream>
#include <iterator>
#include <vector>

int main() {
    std::vector<int> nums{1, 2, 3, 4, 5, 6};
    std::vector<int> evens;
    std::copy_if(nums.begin(), nums.end(), std::back_inserter(evens),
                 [](int x) { return x % 2 == 0; });
    std::transform(evens.begin(), evens.end(), evens.begin(),
                   [](int x) { return x * x; });
    std::cout << "Squared evens:";
    for (int x : evens) std::cout << ' ' << x;
    std::cout << '\n';

    std::vector<int> dup{5, 2, 8, 2, 5, 1, 8};
    std::sort(dup.begin(), dup.end());
    dup.erase(std::unique(dup.begin(), dup.end()), dup.end());
    std::cout << "Unique sorted:";
    for (int x : dup) std::cout << ' ' << x;
    std::cout << '\n';

    std::vector<int> scores{45, 82, 59, 91, 70, 30};
    auto split = std::stable_partition(scores.begin(), scores.end(),
                                       [](int s) { return s >= 60; });
    std::cout << "Passing count: " << (split - scores.begin()) << '\n';

    std::vector<int> lat{18, 120, 42, 310, 95, 205, 64, 150};
    std::partial_sort(lat.begin(), lat.begin() + 3, lat.end(), std::greater<int>{});
    std::cout << "Top 3 latencies: " << lat[0] << ' ' << lat[1] << ' ' << lat[2] << '\n';
}

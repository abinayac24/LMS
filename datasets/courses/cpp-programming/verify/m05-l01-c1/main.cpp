#include <array>
#include <iostream>
#include <vector>

double mean(const std::vector<int>& values) {
    if (values.empty()) return 0.0;
    long long sum = 0;
    for (int v : values) sum += v;
    return static_cast<double>(sum) / static_cast<double>(values.size());
}

int main() {
    std::array<int, 3> rgb{255, 128, 64};
    std::cout << "RGB channels: " << rgb[0] << ", " << rgb[1] << ", " << rgb[2]
              << " (size " << rgb.size() << ")\n";

    std::vector<int> scores{82, 91, 76};
    scores.push_back(95);
    scores.push_back(88);

    std::cout << "Count: " << scores.size() << ", front: " << scores.front()
              << ", back: " << scores.back() << '\n';
    std::cout << "Mean score: " << mean(scores) << '\n';
}

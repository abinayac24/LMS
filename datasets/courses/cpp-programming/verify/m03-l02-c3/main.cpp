#include <iostream>
#include <vector>

int main() {
    std::vector<int> data{4, -2, 9, 0, 15, 7};

    int sum = 0;
    for (int i = 0; i < static_cast<int>(data.size()); ++i) {
        if (data[i] < 0) continue;        // skip negatives
        if (data[i] == 0) break;          // a zero ends the data
        sum += data[i];
    }
    std::cout << "sum before the zero (negatives skipped): " << sum << '\n';

    int total = 0;
    for (const auto& x : data) total += x;
    std::cout << "sum of everything: " << total << '\n';
}

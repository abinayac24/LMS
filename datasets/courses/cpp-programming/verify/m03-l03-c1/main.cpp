#include <iostream>

int main() {
    int value;
    int count = 0, sum = 0, evens = 0;
    int largest = 0, smallest = 0;
    while (std::cin >> value) {
        if (count == 0) {
            largest = smallest = value;
        } else {
            if (value > largest) largest = value;
            if (value < smallest) smallest = value;
        }
        sum += value;
        if (value % 2 == 0) ++evens;
        ++count;
    }
    if (count == 0) {
        std::cout << "no data\n";
        return 0;
    }
    std::cout << "count=" << count << " sum=" << sum << " evens=" << evens
              << " min=" << smallest << " max=" << largest
              << " mean=" << static_cast<double>(sum) / count << '\n';
}

#include <iostream>

int main() {
    int* single = new int(42);
    std::cout << "Heap int: " << *single << '\n';
    delete single;
    single = nullptr;

    std::size_t n = 4;
    int* arr = new int[n];
    for (std::size_t i = 0; i < n; ++i) {
        arr[i] = static_cast<int>((i + 1) * 100);
    }
    int sum = 0;
    for (std::size_t i = 0; i < n; ++i) sum += arr[i];
    std::cout << "Heap array sum: " << sum << '\n';

    delete[] arr;
    arr = nullptr;
}

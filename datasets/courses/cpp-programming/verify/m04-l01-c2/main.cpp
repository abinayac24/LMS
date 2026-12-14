#include <iostream>

void try_to_change(int n) {
    n = 99;
    std::cout << "inside: " << n << '\n';
}

int main() {
    int value = 5;
    try_to_change(value);
    std::cout << "outside: " << value << '\n';
}

#include <iostream>
#include <limits>

int main() {
    int total = 7;
    int count = 2;
    std::cout << "int division: " << total / count << '\n';
    std::cout << "with static_cast: " << static_cast<double>(total) / count << '\n';

    double price = 9.99;
    int whole = static_cast<int>(price);
    std::cout << "9.99 as int: " << whole << '\n';

    char letter = 'A';
    int code = letter;
    char next = static_cast<char>(letter + 1);
    std::cout << "code of A: " << code << ", next letter: " << next << '\n';

    unsigned int u = 0;
    u = u - 1;
    std::cout << "0u - 1 = " << u << '\n';
    std::cout << "int max: " << std::numeric_limits<int>::max() << '\n';
    std::cout << "true + true = " << true + true << '\n';
}

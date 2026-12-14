#include <iostream>

int main() {
    int age = 20;
    bool member = false;
    int count = 0;
    int total = 50;

    std::cout << std::boolalpha;
    std::cout << "age >= 18: " << (age >= 18) << '\n';
    std::cout << "age == 20: " << (age == 20) << '\n';
    std::cout << "age != 20: " << (age != 20) << '\n';
    std::cout << "adult and member: " << (age >= 18 && member) << '\n';
    std::cout << "adult or member: " << (age >= 18 || member) << '\n';
    std::cout << "not member: " << !member << '\n';

    // Short-circuit: the division is never evaluated because count is 0
    std::cout << "safe check: " << (count != 0 && total / count > 10) << '\n';

    std::cout << "2 + 3 * 4 = " << 2 + 3 * 4 << '\n';
    std::cout << "(2 + 3) * 4 = " << (2 + 3) * 4 << '\n';
    std::cout << "10 - 4 - 3 = " << 10 - 4 - 3 << '\n';
}

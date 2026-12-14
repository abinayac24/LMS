#include <iostream>

int main() {
    int a = 5;
    int b = 10;

    const int* ptr_to_const = &a;   // value read-only, pointer can move
    std::cout << *ptr_to_const << ' ';
    ptr_to_const = &b;
    std::cout << *ptr_to_const << '\n';

    int* const const_ptr = &a;      // pointer fixed, value writable
    *const_ptr = 99;
    std::cout << "a is now " << a << '\n';
}

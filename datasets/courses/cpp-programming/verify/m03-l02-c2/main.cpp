#include <iostream>

int main() {
    int value;
    do {
        std::cout << "Enter a number from 1 to 10: ";
        std::cin >> value;
    } while (value < 1 || value > 10);
    std::cout << "\nAccepted " << value << '\n';
}

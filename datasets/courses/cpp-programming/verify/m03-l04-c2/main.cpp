#include <iostream>

int main() {
    for (int i = 1; i <= 15; ++i) {
        if (i % 15 == 0)      std::cout << "FizzBuzz";
        else if (i % 3 == 0)  std::cout << "Fizz";
        else if (i % 5 == 0)  std::cout << "Buzz";
        else                  std::cout << i;
        std::cout << (i < 15 ? " " : "\n");
    }
}

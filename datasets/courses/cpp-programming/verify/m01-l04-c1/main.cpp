#include <iostream>
#include <string>

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cout << "usage: main NAME TIMES\n";
        return 1;                       // non-zero: failure
    }
    std::string name = argv[1];
    int times = std::stoi(argv[2]);     // text "3" -> number 3
    std::cout << "Arguments received: " << argc - 1 << '\n';
    for (int i = 1; i <= times; ++i) {
        std::cout << i << ". Hello, " << name << '\n';
    }
    return 0;
}

#include <iostream>

int main(int argc, char* argv[]) {
    std::cout << "Received " << argc - 1 << " argument(s)\n";
    for (int i = 1; i < argc; ++i) {
        std::cout << i << ": " << argv[i] << '\n';
    }
}

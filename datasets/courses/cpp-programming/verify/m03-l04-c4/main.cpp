#include <iostream>
#include <vector>

int main() {
    const int secret = 42;
    std::vector<int> guesses{50, 25, 40, 42, 7};
    int attempts = 0;
    for (int g : guesses) {
        ++attempts;
        if (g == secret) {
            std::cout << g << ": correct\n";
            break;
        }
        std::cout << g << ": " << (g > secret ? "high" : "low") << '\n';
    }
    std::cout << "attempts: " << attempts << '\n';
}

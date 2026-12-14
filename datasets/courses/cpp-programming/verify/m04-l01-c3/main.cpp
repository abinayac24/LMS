#include <iostream>
#include <string>

std::string greet(const std::string& name, const std::string& greeting = "Hello") {
    return greeting + ", " + name + "!";
}

int max_of(int a, int b) { return a > b ? a : b; }
double max_of(double a, double b) { return a > b ? a : b; }
std::string max_of(const std::string& a, const std::string& b) { return a > b ? a : b; }

int main() {
    std::cout << greet("Ana") << '\n';
    std::cout << greet("Ben", "Good morning") << '\n';
    std::cout << max_of(3, 8) << ' ' << max_of(2.5, 1.5) << ' ' << max_of(std::string("pear"), std::string("apple")) << '\n';
}

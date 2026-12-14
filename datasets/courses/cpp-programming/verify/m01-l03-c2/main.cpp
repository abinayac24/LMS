#include <iostream>

int main() {
    // Chained output: each << sends one more value
    std::cout << "Course: " << "C++ Programming" << '\n';
    std::cout << "Modules: " << 18 << '\n';
    std::cout << "Hours: " << 60 << ", lessons per module: " << 6 << '\n';

    /* Arithmetic is evaluated before printing */
    std::cout << "Minutes of study: " << 60 * 60 << '\n';
    std::cout << "Tab\tseparated\tcolumns\n";
    std::cout << "A quote: \"C++\" and a backslash: \\\n";
}

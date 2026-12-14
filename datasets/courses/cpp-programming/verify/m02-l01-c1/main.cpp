#include <iostream>

int main() {
    int age = 21;
    double height = 1.75;
    char grade = 'A';
    bool enrolled = true;
    long long population = 8'100'000'000LL;

    std::cout << "age: " << age << '\n';
    std::cout << "height: " << height << '\n';
    std::cout << "grade: " << grade << '\n';
    std::cout << "enrolled: " << enrolled << '\n';
    std::cout << std::boolalpha << "enrolled (boolalpha): " << enrolled << '\n';
    std::cout << "population: " << population << '\n';
    std::cout << "sizeof(char) = " << sizeof(char)
              << ", sizeof(int) = " << sizeof(int)
              << ", sizeof(double) = " << sizeof(double)
              << ", sizeof(long long) = " << sizeof(long long) << '\n';
}

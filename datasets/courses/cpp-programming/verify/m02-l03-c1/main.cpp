#include <iostream>
#include <string>

int main() {
    std::string name;
    int age = 0;
    double gpa = 0.0;

    std::cout << "Name: ";
    std::getline(std::cin, name);
    std::cout << "Age: ";
    std::cin >> age;
    std::cout << "GPA: ";
    std::cin >> gpa;

    std::cout << '\n' << "Hello, " << name << "!\n";
    std::cout << "Next year you will be " << age + 1 << ".\n";
    std::cout << "GPA out of 10: " << gpa << '\n';
}

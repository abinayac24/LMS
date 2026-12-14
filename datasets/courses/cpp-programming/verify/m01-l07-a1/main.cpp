// Course welcome card - CPP-101 Module 1 assignment
#include <iostream>

int main() {
    const int hours_per_week = 6;
    const int weeks = 10;

    std::cout << "********************************\n";
    std::cout << "Learner: Ravi Kumar\n";
    std::cout << "Course:  CPP-101 C++ Programming\n";
    std::cout << "Hours per week: " << hours_per_week << '\n';
    std::cout << "Weeks: " << weeks << '\n';
    std::cout << "Total study hours: " << hours_per_week * weeks << '\n';
    std::cout << "Motto: \"Compile early, compile often\"\n";
    std::cout << "Work folder: C:\\dev\\cpp-course\n";
    std::cout << "********************************\n";
    return 0;
}

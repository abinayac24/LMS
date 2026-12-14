## Learning objectives

By the end of this assignment you will be able to:

- produce formatted multi-line console output that matches an exact specification,
- use escape sequences (`\"`, `\\`, `\n`) accurately inside C++ string literals,
- combine `const` variables and arithmetic expressions with chained `std::cout` statements,
- compile a standalone C++20 source file with strict compiler warnings enabled and zero warnings.

## Before you begin

Automated tests compare program output character by character, including spaces, punctuation, and line endings. Read every line of the specification carefully before writing `welcome.cpp`, and verify your output in a terminal before submitting. Keep your source file neatly formatted with a short header comment explaining what the program does.

## Assignment: Course Welcome Card

Write a program `welcome.cpp` that prints a "welcome card" for a learner starting this course. The output must match the specification exactly, because automated graders compare text character by character. The learner's details are fixed in the program for now (input comes in Module 2).

### Requirements

1. Print a top and bottom border of exactly 32 `*` characters.
2. Print the learner name `Ravi Kumar` and the course `CPP-101 C++ Programming`, each on a labelled line.
3. Print the number of study hours per week (6) and the total weeks (10), and a line with the computed total hours (do the multiplication in code).
4. Print one line containing a double-quoted motto and one line containing a Windows path with backslashes, using escape sequences.
5. Compile without warnings using `-Wall -Wextra` and return 0 from main.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Output matches the specification exactly | 40 |
| Computed value done in code, not typed | 15 |
| Correct escape sequences | 15 |
| Compiles without warnings | 15 |
| Readable layout and a header comment | 15 |

### Hints

- Build the border with a string literal of 32 asterisks; count carefully.
- Use `\"` for quotes and `\\` for each backslash inside string literals.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Welcome card reference solution

```cpp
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
```

Expected output:

```text
********************************
Learner: Ravi Kumar
Course:  CPP-101 C++ Programming
Hours per week: 6
Weeks: 10
Total study hours: 60
Motto: "Compile early, compile often"
Work folder: C:\dev\cpp-course
********************************
```

`const int` gives the two numbers names (constants are covered in Module 2), and the total is computed as `6 * 10`. Each backslash in the path is written as `\\` and the quotes of the motto as `\"`.

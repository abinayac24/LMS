## Learning objectives

By the end of this assignment you will be able to:

- store and process tabular student records with `std::vector` and `std::string`,
- parse delimited input lines cleanly without fragile hardcoded indices,
- compute per-student averages, per-assessment averages, and letter grades,
- format a clean summary report with zero compiler warnings.

## Input and edge-case notes

Read `n` student lines from standard input, where each line contains `name,score1,score2,score3`. Parse the comma-separated fields using `std::string::find` and `std::stoi`. Verify that each student has three valid scores, compute each student's average to two decimal places, assign a letter grade (`A` >= 90, `B` >= 80, `C` >= 70, `D` >= 60, else `F`), and print the class top scorer at the end.

## Assignment: Gradebook Matrix Processor

Write a program that reads a count `n` followed by `n` comma-separated lines `Name,S1,S2,S3` from standard input, computes each student's average and letter grade, computes the class average for each of the 3 quizzes, and prints the top student.

### Requirements

1. Parse each `Name,S1,S2,S3` line using string searching (`find` and `substr`), not external libraries.
2. Store names in `std::vector<std::string>` and scores in `std::vector<std::array<int, 3>>`.
3. Print each student's name, average (2 decimal places), and letter grade (`A/B/C/D/F`).
4. Print the per-quiz class averages across all `n` students.
5. Identify and print the highest-scoring student by average.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Input parsing with std::string | 25 |
| Use of std::vector and std::array | 20 |
| Student averages and letter grades | 25 |
| Quiz averages and top student | 15 |
| Clean structure and zero warnings | 15 |

### Hints

- Use `std::getline(std::cin >> std::ws, line)` after reading `n` so the leftover newline is skipped.
- Write a helper function `char letter_grade(double avg)` and a helper `split_csv` function.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Gradebook reference solution

```cpp
#include <array>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

char letter_grade(double avg) {
    if (avg >= 90.0) return 'A';
    if (avg >= 80.0) return 'B';
    if (avg >= 70.0) return 'C';
    if (avg >= 60.0) return 'D';
    return 'F';
}

std::vector<std::string> split_csv(const std::string& line) {
    std::vector<std::string> out;
    std::size_t start = 0;
    while (true) {
        auto pos = line.find(',', start);
        if (pos == std::string::npos) {
            out.push_back(line.substr(start));
            break;
        }
        out.push_back(line.substr(start, pos - start));
        start = pos + 1;
    }
    return out;
}

int main() {
    int n = 0;
    std::cin >> n;
    std::vector<std::string> names;
    std::vector<std::array<int, 3>> scores;

    for (int i = 0; i < n; ++i) {
        std::string line;
        std::getline(std::cin >> std::ws, line);
        auto cols = split_csv(line);
        names.push_back(cols[0]);
        scores.push_back({std::stoi(cols[1]), std::stoi(cols[2]), std::stoi(cols[3])});
    }

    std::cout << std::fixed << std::setprecision(2);
    std::array<double, 3> quiz_totals{0.0, 0.0, 0.0};
    std::size_t best_idx = 0;
    double best_avg = -1.0;

    for (std::size_t i = 0; i < names.size(); ++i) {
        double sum = 0.0;
        for (std::size_t q = 0; q < 3; ++q) {
            sum += scores[i][q];
            quiz_totals[q] += scores[i][q];
        }
        double avg = sum / 3.0;
        if (avg > best_avg) {
            best_avg = avg;
            best_idx = i;
        }
        std::cout << names[i] << ": avg=" << avg << " grade=" << letter_grade(avg) << '\n';
    }

    std::cout << "Quiz averages: "
              << quiz_totals[0] / n << ", "
              << quiz_totals[1] / n << ", "
              << quiz_totals[2] / n << '\n';
    std::cout << "Top student: " << names[best_idx] << " (" << best_avg << ")\n";
}
```

Input used for this run:

```text
4
Asha,92,88,95
Bilal,78,84,80
Clara,65,70,68
Dev,96,94,91
```

Expected output:

```text
Asha: avg=91.67 grade=A
Bilal: avg=80.67 grade=B
Clara: avg=67.67 grade=D
Dev: avg=93.67 grade=A
Quiz averages: 82.75, 84.00, 83.50
Top student: Dev (93.67)
```

Reads 4 comma-separated student lines, stores fixed 3-quiz tuples in `std::array<int, 3>`, computes individual and quiz averages, and prints the top student.

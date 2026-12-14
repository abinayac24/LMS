## Learning objectives

By the end of this assignment you will be able to:

- read and validate a supporting CSV input file using `std::ifstream` and `std::istringstream`,
- write a formatted summary report file with `std::ofstream` and verify its size via `std::filesystem`,
- handle malformed input lines gracefully by reporting them without crashing.

## Design and edge-case notes

Read `students.csv` (`name,score1,score2,score3`), skip the header line, ignore blank lines, and validate that each row has 4 comma-separated columns and integer scores in `[0, 100]`. Malformed rows should be counted and reported on `std::cout` as warnings without aborting valid rows. Write the formatted passing/failing summary to a temporary report file, read it back to print its contents and byte size, and clean up the temporary file before exiting.

## Assignment: CSV Grade & Report Exporter

Process `students.csv` containing both valid rows and one malformed row, compute each valid student's average and status (`PASS` >= 60, else `FAIL`), write an aligned report via `std::ofstream`, verify its size with `std::filesystem::file_size`, and print the report.

### Requirements

1. Open `students.csv` with `std::ifstream` and check `if (!in)`.
2. Parse each row with `std::istringstream`; report malformed rows (wrong column count or score outside `0..100`) without aborting.
3. Write an aligned report using `<iomanip>` (`setw`, `fixed`, `setprecision(2)`) to a temp path via `std::ofstream`.
4. Close the output stream, query `std::filesystem::file_size`, print the file contents back via `std::ifstream`, and remove the temp file.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| CSV parsing and error resilience | 30 |
| Score validation (0..100) | 20 |
| Formatted ofstream report | 25 |
| Filesystem check and cleanup | 15 |
| Zero compiler warnings | 10 |

### Hints

- Wrap `std::stoi` in `try/catch` inside a row-parser helper so non-numeric scores turn into a clean row warning.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: CSV report exporter reference solution

```cpp
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;

struct StudentResult {
    std::string name;
    double avg;
    bool passed;
};

int main() {
    std::ifstream in("students.csv");
    if (!in) {
        std::cerr << "Failed to open students.csv\n";
        return 1;
    }

    std::vector<StudentResult> results;
    std::string line;
    std::getline(in, line); // header
    int line_no = 1;
    int skipped = 0;

    while (std::getline(in, line)) {
        ++line_no;
        if (line.empty()) continue;
        std::istringstream row(line);
        std::string col;
        std::vector<std::string> cols;
        while (std::getline(row, col, ',')) cols.push_back(col);
        if (cols.size() != 4) {
            std::cout << "Skipping line " << line_no << ": expected 4 columns\n";
            ++skipped;
            continue;
        }
        try {
            int sum = 0;
            bool ok = true;
            for (std::size_t i = 1; i <= 3; ++i) {
                int s = std::stoi(cols[i]);
                if (s < 0 || s > 100) ok = false;
                sum += s;
            }
            if (!ok) {
                std::cout << "Skipping line " << line_no << ": score out of range\n";
                ++skipped;
                continue;
            }
            double avg = sum / 3.0;
            results.push_back({cols[0], avg, avg >= 60.0});
        } catch (const std::exception&) {
            std::cout << "Skipping line " << line_no << ": invalid number\n";
            ++skipped;
        }
    }

    fs::path report_path = fs::temp_directory_path() / "cpp101_grade_report.txt";
    {
        std::ofstream out(report_path);
        out << std::fixed << std::setprecision(2);
        for (const auto& r : results) {
            out << std::left << std::setw(10) << r.name
                << std::right << std::setw(7) << r.avg
                << "  " << (r.passed ? "PASS" : "FAIL") << '\n';
        }
        out << "Valid: " << results.size() << ", Skipped: " << skipped << '\n';
    }

    std::cout << "Report non-empty: " << std::boolalpha << (fs::file_size(report_path) > 0) << '\n';
    std::ifstream rep(report_path);
    std::cout << rep.rdbuf();
    rep.close();
    fs::remove(report_path);
}
```

Supporting file `students.csv`:

```text
name,s1,s2,s3
Asha,88,92,85
Bilal,52,58,55
BadRow,90,120,80
Clara,74,80,78
```

Expected output:

```text
Skipping line 4: score out of range
Report non-empty: true
Asha        88.33  PASS
Bilal       55.00  FAIL
Clara       77.33  PASS
Valid: 3, Skipped: 1
```

Skips the bad row gracefully (`line 4`), writes the aligned report, confirms non-zero file size, prints the report, and removes the temporary file.

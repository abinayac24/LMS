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

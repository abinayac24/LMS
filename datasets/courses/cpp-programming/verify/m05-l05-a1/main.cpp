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

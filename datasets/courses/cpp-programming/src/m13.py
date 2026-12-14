from h import L, C, Q, A, M
from links import links

file_io = L("File Handling with <fstream> and <filesystem>", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- read and write text files safely using `std::ifstream` and `std::ofstream`,
- check stream state (`is_open()`, `while (std::getline(in, line))`) without the `while (!in.eof())` bug,
- read and write fixed binary records using `std::ios::binary`, `.write()`, and `.read()`,
- inspect paths and directory metadata portably using C++17 `std::filesystem`.

## Text file I/O with fstream

Files in C++ follow the exact same stream model as `std::cin` and `std::cout`:
- `std::ifstream in("data.txt");` opens a file for reading (and closes it automatically when `in` leaves scope — RAII!).
- `std::ofstream out("report.txt");` creates or truncates a file for writing (use `std::ios::app` to append).

**Never write `while (!in.eof())`** — `eof()` only becomes `true` *after* a read attempts to go past the end of the file, causing the last line to be processed twice. Always put the read operation itself in the loop condition: `while (std::getline(in, line))`.

## Binary I/O and std::filesystem

For compact data dumps, open with `std::ios::binary` so line endings (`\n` vs `\r\n`) are not translated. Meanwhile, `<filesystem>` (`namespace fs = std::filesystem;`) gives portable path joining (`dir / "file.txt"`), existence checks (`fs::exists`), and file sizes (`fs::file_size`).

## Real-world application and common mistakes

Build tools, static analyzers, and configuration loaders use `<filesystem>` to discover source files recursively (`fs::recursive_directory_iterator`), verify output folders (`fs::create_directories`), and stream text files without platform-specific `#ifdef _WIN32` path hacks. Always check `if (!in)` right after opening a file, avoid `while (!in.eof())`, and prefer RAII scope blocks (or explicit `.close()` before `fs::remove`) so Windows file locks do not block removing a temporary file that is still open.
""", code=[
    C("Writing, reading and inspecting a text file with fstream and filesystem", r"""
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>

namespace fs = std::filesystem;

int main() {
    const fs::path p = fs::temp_directory_path() / "cpp101_notes.txt";
    {
        std::ofstream out(p);
        if (!out) {
            std::cerr << "Cannot open for writing\n";
            return 1;
        }
        out << "C++20 File I/O\nLine two\nLine three\n";
    } // out closes automatically here

    std::ifstream in(p);
    std::string line;
    int count = 0;
    while (std::getline(in, line)) {
        ++count;
        std::cout << count << ": " << line << '\n';
    }
    in.close();

    std::cout << "File size bytes: " << fs::file_size(p) << '\n';
    fs::remove(p);
}
""", r"""
1: C++20 File I/O
2: Line two
3: Line three
File size bytes: 35
""", "Writing inside an inner `{}` block flushes and closes `out` before `in` opens the same file. `fs::temp_directory_path()` avoids cluttering the working directory."),
], links=links("fstream", "manip"))

streams_csv = L("String Streams, Formatting and Structured File Parsing", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- parse and format in-memory strings using `std::istringstream` and `std::ostringstream`,
- parse structured CSV/TSV files cleanly with error handling per record,
- build formatted tabular reports using `<iomanip>` (`setw`, `left`, `right`, `fixed`, `setprecision`).

## In-memory streams (<sstream>)

`std::istringstream` treats a `std::string` like an input stream, making it easy to read a whole line with `std::getline(file, line)` and then tokenize fields from that line independently. Separating line reading from line parsing prevents one malformed line from desynchronizing all following lines!

`std::ostringstream` builds complex formatted text in memory before writing to a file, socket, or log.

## Real-world application and common mistakes

Data importers, ETL tools, and financial batch loaders read line-by-line with `std::getline`, parse each line in an `istringstream`, log malformed rows with their line numbers, and write clean reports via `ofstream`. Using `std::ostringstream` lets libraries construct complex formatted diagnostics or SQL/JSON fragments in memory before emitting them atomically to logs or files.

Avoid `std::setw` persistence assumptions: `setw(n)` applies only to the **very next** output field, whereas `std::left`, `std::fixed`, and `std::setprecision` stay active until changed. Also remember that writing raw C++ structs directly in binary mode (`write(reinterpret_cast<const char*>(&r), sizeof(r))`) is only safe for trivially copyable types on the same architecture — never dump structs containing `std::string` or pointers directly to disk! For cross-platform binary protocols, serialize fixed-width integers (`std::int32_t`, `std::uint64_t`) in an explicit byte order such as big-endian network order.
""", code=[
    C("Line-oriented CSV parsing and binary record round-trip", r"""
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct SensorReading {
    std::int32_t id;
    double celsius;
};

int main() {
    std::string csv = "101,22.5\n102,24.75\n103,19.25\n";
    std::istringstream in_csv(csv);
    std::vector<SensorReading> readings;
    std::string line;

    while (std::getline(in_csv, line)) {
        std::istringstream row(line);
        std::string id_str, temp_str;
        if (std::getline(row, id_str, ',') && std::getline(row, temp_str)) {
            readings.push_back({std::stoi(id_str), std::stod(temp_str)});
        }
    }

    auto bin_path = std::filesystem::temp_directory_path() / "cpp101_sensors.bin";
    {
        std::ofstream bout(bin_path, std::ios::binary);
        for (const auto& r : readings) {
            bout.write(reinterpret_cast<const char*>(&r), sizeof(r));
        }
    }

    std::ifstream bin(bin_path, std::ios::binary);
    SensorReading rec{};
    std::cout << std::fixed << std::setprecision(2);
    while (bin.read(reinterpret_cast<char*>(&rec), sizeof(rec))) {
        std::cout << "Sensor #" << rec.id << " -> " << std::setw(6) << rec.celsius << " C\n";
    }
    bin.close();
    std::filesystem::remove(bin_path);
}
""", r"""
Sensor #101 ->  22.50 C
Sensor #102 ->  24.75 C
Sensor #103 ->  19.25 C
""", "Parses CSV lines with `istringstream` + `getline(row, field, ',')`, serializes fixed trivially-copyable structs to binary, and reads them back."),
], links=links("sstream", "fstream"))

practice = L("Practice: File I/O and Stream Parsing", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- process text files line by line and aggregate statistics,
- copy and transform files using streams without loading huge files completely into RAM,
- spot the classic `while (!in.eof())` double-read bug.

## Beginner

**B1. Line, word, and character counter.** Write a file with 3 lines, reopen it, and print total lines, whitespace-separated words, and characters.

## Intermediate

**I1. Log filter.** Read an input file of `[INFO]` / `[ERROR]` lines and write only `[ERROR]` lines with line numbers into a second output file.

## Advanced

**A1. Expense ledger summarizer.** Read `extra_files` (`expenses.csv` with `category,amount`) and print category subtotals formatted into a neat aligned table.

## Debugging exercise

```cpp
std::ifstream in("nums.txt"); // contains: 10 20
int x;
while (!in.eof()) {
    in >> x;
    std::cout << x << ' '; // BUG: prints "10 20 20 "!
}
```

**What is wrong?** After reading `20`, `eof()` is still `false` because the stream hasn't tried reading past `20` yet. The next `in >> x` fails at EOF, leaves `x == 20`, and prints `20` a second time! Write `while (in >> x)` instead.

## Real-world scenario: streaming log archiver

Server utilities stream multi-gigabyte logs line-by-line with `std::getline` and write filtered output directly to an output `ofstream`, keeping memory usage under a few kilobytes regardless of file size. Using `std::istringstream` per line isolates parsing errors to individual rows.

## Self-check extension

Extend the `expenses.csv` summarizer to also compute and print the percentage share of the grand total for each category. Guard against division by zero when the input file contains only a header row and zero transaction rows, and verify that trailing empty lines in the CSV do not produce blank categories.
""", code=[
    C("A1 solution: reading bundled expenses.csv and printing aligned summary", r"""
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>

int main() {
    std::ifstream in("expenses.csv");
    if (!in) {
        std::cerr << "Cannot open expenses.csv\n";
        return 1;
    }
    std::map<std::string, double> totals;
    std::string line;
    std::getline(in, line); // skip header
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        std::istringstream row(line);
        std::string cat, amt_str;
        if (std::getline(row, cat, ',') && std::getline(row, amt_str)) {
            totals[cat] += std::stod(amt_str);
        }
    }

    std::cout << std::fixed << std::setprecision(2);
    double grand = 0.0;
    for (const auto& [cat, amt] : totals) {
        std::cout << std::left << std::setw(12) << cat << std::right << std::setw(8) << amt << '\n';
        grand += amt;
    }
    std::cout << std::left << std::setw(12) << "TOTAL" << std::right << std::setw(8) << grand << '\n';
}
""", r"""
Cloud         200.00
Meals          32.25
Travel         63.75
TOTAL         296.00
""", "Reads `expenses.csv` from the current directory, skips the header line, aggregates by category in `std::map`, and prints a right-aligned currency column.",
      extra_files={"expenses.csv": "category,amount\nCloud,120.50\nTravel,45.00\nCloud,79.50\nMeals,32.25\nTravel,18.75\n"}),
])

quiz = L("Quiz: File I/O and Streams", 20, r"""
## Learning objectives

- Check your understanding of `ifstream`/`ofstream`, stream loop idioms, binary mode, and `std::filesystem`.
""", quiz=[
    Q("mcq", "What is the correct idiom to read every line of a `std::ifstream in`?", 1,
      "Putting `std::getline(in, line)` inside the `while` condition checks whether the read itself succeeded.",
      options=["while (!in.eof()) { std::getline(in, line); }", "while (std::getline(in, line))", "for (int i = 0; !in.fail(); ++i)", "while (in.good())"]),
    Q("mcq", "Which open mode appends to an existing file instead of truncating it?", 2,
      "`std::ios::app` seeks to the end before every write instead of erasing existing content.",
      options=["std::ios::in", "std::ios::trunc", "std::ios::app", "std::ios::binary"]),
    Q("truefalse", "A `std::ofstream` closes automatically when it leaves scope, even if an exception is thrown.", True,
      "File streams follow RAII and close the underlying OS file handle in their destructor."),
    Q("fill", "Which C++17 namespace provides portable `path`, `exists`, and `file_size` operations?", "std::filesystem",
      "`<filesystem>` provides `std::filesystem` (commonly aliased `namespace fs = std::filesystem;`)."),
    Q("short", "Why does `std::setw(10)` behave differently from `std::fixed` or `std::setprecision(2)`?",
      "`std::setw` only applies to the immediately following stream insertion, whereas `std::fixed` and `std::setprecision` persist until changed.",
      "Always place `std::setw` right before each padded value."),
    Q("truefalse", "Writing a struct containing a `std::string` directly to a binary file with `out.write(reinterpret_cast<char*>(&obj), sizeof(obj))` safely saves the string's text.", False,
      "`std::string` contains internal pointers/metadata rather than fixed inline characters for arbitrary lengths; serialize its length and `.data()` characters explicitly instead."),
    Q("mcq", "Which stream class parses tokens from an in-memory `std::string` line by line?", 1,
      "`std::istringstream` wraps a `std::string` as an input stream.",
      options=["std::ofstream", "std::istringstream", "std::filesystem::path", "std::fstream"]),
])

assignment = L("Assignment: CSV Grade & Report Exporter", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- read and validate a supporting CSV input file using `std::ifstream` and `std::istringstream`,
- write a formatted summary report file with `std::ofstream` and verify its size via `std::filesystem`,
- handle malformed input lines gracefully by reporting them without crashing.

## Design and edge-case notes

Read `students.csv` (`name,score1,score2,score3`), skip the header line, ignore blank lines, and validate that each row has 4 comma-separated columns and integer scores in `[0, 100]`. Malformed rows should be counted and reported on `std::cout` as warnings without aborting valid rows. Write the formatted passing/failing summary to a temporary report file, read it back to print its contents and byte size, and clean up the temporary file before exiting.
""", assignment=A(
    "CSV Grade & Report Exporter",
    r"""
Process `students.csv` containing both valid rows and one malformed row, compute each valid student's average and status (`PASS` >= 60, else `FAIL`), write an aligned report via `std::ofstream`, verify its size with `std::filesystem::file_size`, and print the report.
""",
    [
        "Open `students.csv` with `std::ifstream` and check `if (!in)`.",
        "Parse each row with `std::istringstream`; report malformed rows (wrong column count or score outside `0..100`) without aborting.",
        "Write an aligned report using `<iomanip>` (`setw`, `fixed`, `setprecision(2)`) to a temp path via `std::ofstream`.",
        "Close the output stream, query `std::filesystem::file_size`, print the file contents back via `std::ifstream`, and remove the temp file.",
    ],
    [("CSV parsing and error resilience", 30), ("Score validation (0..100)", 20),
     ("Formatted ofstream report", 25), ("Filesystem check and cleanup", 15),
     ("Zero compiler warnings", 10)],
    ["Wrap `std::stoi` in `try/catch` inside a row-parser helper so non-numeric scores turn into a clean row warning."],
    C("CSV report exporter reference solution", r"""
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
""", r"""
Skipping line 4: score out of range
Report non-empty: true
Asha        88.33  PASS
Bilal       55.00  FAIL
Clara       77.33  PASS
Valid: 3, Skipped: 1
""", "Skips the bad row gracefully (`line 4`), writes the aligned report, confirms non-zero file size, prints the report, and removes the temporary file.",
      extra_files={"students.csv": "name,s1,s2,s3\nAsha,88,92,85\nBilal,52,58,55\nBadRow,90,120,80\nClara,74,80,78\n"}),
))

MODULE = M("File I/O, Streams and Text Processing",
           "ifstream, ofstream, binary mode, std::filesystem, istringstream/ostringstream and formatted reporting.",
           [file_io, streams_csv], [practice], [quiz, assignment])

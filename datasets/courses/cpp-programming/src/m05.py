from h import L, C, Q, A, M
from links import links

vectors = L("Fixed and Dynamic Arrays: std::array and std::vector", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain why modern C++ prefers `std::array` and `std::vector` over raw C-style arrays,
- construct, index, resize, and iterate over `std::vector<T>` safely,
- distinguish `.size()`, `.capacity()`, `.reserve()`, and `.at()` vs `operator[]`,
- pass containers to functions by `const&` (read-only) or `&` (in-place modification).

## Why std::vector and std::array beat raw arrays

A raw C-style array (`int a[5]`) does not know its own length when passed to a function — it silently **decays** to a pointer (`int*`). That makes out-of-bounds bugs easy and forces you to pass a separate size parameter everywhere.

Modern C++ offers two safer alternatives in the standard library:

| Container | Header | Size fixed at compile time? | Knows `.size()`? | Typical use |
|---|---|---|---|---|
| `std::array<T, N>` | `<array>` | Yes | Yes | Small fixed buffers, RGB colours, 3D coordinates |
| `std::vector<T>` | `<vector>` | No (grows dynamically) | Yes | Default sequence container for almost everything |
| `T a[N]` (raw array) | built-in | Yes | No (decays to pointer) | Interfacing with legacy C APIs |

## Working with std::vector

`std::vector` stores elements contiguously in heap memory. Accessing element `i` takes constant time, and appending at the back with `push_back` or `emplace_back` takes amortized constant time.

- `v[i]` does **no bounds checking** (fast, undefined behaviour if `i >= v.size()`).
- `v.at(i)` checks bounds and throws `std::out_of_range` if invalid.
- `v.reserve(n)` pre-allocates capacity for at least `n` elements without changing `.size()`, avoiding repeated reallocations in tight loops.

## Common mistakes

- Calling `v.front()` or `v.back()` on an empty vector without checking `v.empty()` first.
- Using a signed `int` loop index when comparing against `v.size()` (which is `std::size_t`, unsigned), triggering `-Wsign-compare` warnings. Prefer range-based `for` or `std::size_t`.
- Confusing `v.resize(n)` (creates `n` elements) with `v.reserve(n)` (allocates raw capacity only; `size()` stays 0).
""", code=[
    C("std::array and std::vector basics", r"""
#include <array>
#include <iostream>
#include <vector>

double mean(const std::vector<int>& values) {
    if (values.empty()) return 0.0;
    long long sum = 0;
    for (int v : values) sum += v;
    return static_cast<double>(sum) / static_cast<double>(values.size());
}

int main() {
    std::array<int, 3> rgb{255, 128, 64};
    std::cout << "RGB channels: " << rgb[0] << ", " << rgb[1] << ", " << rgb[2]
              << " (size " << rgb.size() << ")\n";

    std::vector<int> scores{82, 91, 76};
    scores.push_back(95);
    scores.push_back(88);

    std::cout << "Count: " << scores.size() << ", front: " << scores.front()
              << ", back: " << scores.back() << '\n';
    std::cout << "Mean score: " << mean(scores) << '\n';
}
""", r"""
RGB channels: 255, 128, 64 (size 3)
Count: 5, front: 82, back: 88
Mean score: 86.4
""", "`std::array<int, 3>` holds 3 stack-allocated integers and knows its `.size()`. `std::vector<int>` grows dynamically via `push_back` and is passed to `mean` by `const&` to avoid copying."),
    C("Capacity vs size and 2D grids", r"""
#include <iostream>
#include <vector>

int main() {
    std::vector<int> nums;
    nums.reserve(8);
    std::cout << "After reserve(8): size=" << nums.size()
              << ", capacity=" << nums.capacity() << '\n';

    for (int i = 1; i <= 5; ++i) nums.push_back(i * 10);
    std::cout << "After 5 pushes: size=" << nums.size()
              << ", at(2)=" << nums.at(2) << '\n';

    // 3x4 multiplication table stored as vector of vectors
    std::vector<std::vector<int>> grid(3, std::vector<int>(4, 0));
    for (std::size_t r = 0; r < grid.size(); ++r) {
        for (std::size_t c = 0; c < grid[r].size(); ++c) {
            grid[r][c] = static_cast<int>((r + 1) * (c + 1));
            std::cout << grid[r][c] << (c + 1 == grid[r].size() ? '\n' : ' ');
        }
    }
}
""", r"""
After reserve(8): size=0, capacity=8
After 5 pushes: size=5, at(2)=30
1 2 3 4
2 4 6 8
3 6 9 12
""", "`reserve(8)` allocates storage ahead of time while leaving `size()` at 0. Nested `std::vector<std::vector<int>>` represents a 2D table of arbitrary runtime dimensions."),
], links=links("vector", "array"))

strings = L("Text in C++: std::string and std::string_view", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- create, concatenate, search, slice, and modify `std::string` objects safely,
- explain why `std::string` replaces null-terminated `char*` C strings in application code,
- use `std::string_view` (C++17) for zero-copy read-only string parameters,
- handle line-based input with `std::getline` and avoid newline pitfalls after `std::cin >>`.

## std::string vs C-style strings

A C-style string is a `char` array ending with `'\0'`. Forgetting space for the null byte or calling `strcpy` into a small buffer causes classic buffer-overflow bugs. `std::string` (in `<string>`) manages its own memory automatically, tracks its `.size()`, and grows as needed.

Useful `std::string` operations:
- `s.empty()`, `s.size()`, `s + t`, `s += "!"`
- `s.find("sub")` returns the index of the first match, or `std::string::npos` if not found.
- `s.substr(pos, len)` returns a new string slice starting at `pos`.
- `s.starts_with("http")` and `s.ends_with(".cpp")` (C++20).

## Zero-copy views with std::string_view

Suppose a function only **reads** text: `void log_error(std::string_view msg)`. If you call `log_error("Disk full")`, `std::string` would allocate heap memory to copy the literal; `std::string_view` (in `<string_view>`) simply stores a pointer and length — zero allocation, works for literals, `std::string`, and substrings alike.

**Lifetime rule:** never store a `std::string_view` that outlives the `std::string` it points to, or return a `string_view` to a local temporary string.

## Real-world application and common mistakes

Configuration parsers, log processors, and command-line tools rely heavily on `std::string_view` slicing (`remove_prefix`, `substr`) to tokenize lines without allocating thousands of tiny strings. A frequent bug when mixing `std::cin >> x` and `std::getline(std::cin, line)` is leaving a trailing `'\n'` in the stream; clear it with `std::cin >> std::ws` before `getline`.
""", code=[
    C("Searching, slicing and C++20 string checks", r"""
#include <iostream>
#include <string>
#include <string_view>

void inspect_filename(std::string_view name) {
    std::cout << "File: " << name << " (len " << name.size() << ")";
    if (name.ends_with(".cpp")) {
        std::cout << " -> C++ source";
    }
    auto dot = name.rfind('.');
    if (dot != std::string_view::npos) {
        std::cout << ", ext=" << name.substr(dot);
    }
    std::cout << '\n';
}

int main() {
    std::string path = "src/engine/renderer.cpp";
    auto slash = path.rfind('/');
    std::string file = (slash == std::string::npos) ? path : path.substr(slash + 1);
    inspect_filename(file);
    inspect_filename("CMakeLists.txt");

    std::string line = "user=asha;role=admin";
    auto eq = line.find('=');
    auto semi = line.find(';');
    std::cout << "User: " << line.substr(eq + 1, semi - eq - 1) << '\n';
}
""", r"""
File: renderer.cpp (len 12) -> C++ source, ext=.cpp
File: CMakeLists.txt (len 14), ext=.txt
User: asha
""", "`rfind` locates the last `/` or `.`. Passing `file` (`std::string`) and `\"CMakeLists.txt\"` (string literal) to `inspect_filename(std::string_view)` avoids extra heap allocations."),
    C("Parsing CSV-style records with string_view", r"""
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

std::vector<std::string_view> split_sv(std::string_view text, char delim) {
    std::vector<std::string_view> parts;
    std::size_t start = 0;
    while (start <= text.size()) {
        auto pos = text.find(delim, start);
        if (pos == std::string_view::npos) {
            parts.push_back(text.substr(start));
            break;
        }
        parts.push_back(text.substr(start, pos - start));
        start = pos + 1;
    }
    return parts;
}

int main() {
    std::string record = "CPP-101,C++ Programming,64,Intermediate";
    auto fields = split_sv(record, ',');
    for (std::size_t i = 0; i < fields.size(); ++i) {
        std::cout << i << ": [" << fields[i] << "]\n";
    }
}
""", r"""
0: [CPP-101]
1: [C++ Programming]
2: [64]
3: [Intermediate]
""", "Because `record` stays alive until `main` returns, the `std::string_view` slices inside `fields` remain valid and point directly into `record`'s buffer."),
], links=links("string", "string_view"))

practice = L("Practice: Vector and String Exercises", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- transform and filter `std::vector` data in place and into new vectors,
- build 2D matrix operations such as row sums and transposition,
- normalize, tokenize, and validate text using `std::string` and `<cctype>`,
- diagnose out-of-bounds and dangling `std::string_view` bugs.

## Beginner

**B1. Reverse and deduplicate.** Given `{4, 2, 4, 7, 2, 9}`, build a vector containing the unique elements in order of first appearance (`4 2 7 9`).

**B2. Case-insensitive vowel counter.** Count vowels (`a, e, i, o, u`) in `"Modern C++20"` using `std::tolower` safely (cast `char` to `unsigned char` before passing to `<cctype>` functions).

## Intermediate

**I1. Matrix transpose.** Given a 2x3 matrix in `std::vector<std::vector<int>>`, produce its 3x2 transpose and print it.

**I2. Word frequency trim.** Remove leading and trailing spaces from `"   hello   cpp   "` without using regex.

## Advanced

**A1. Run-length encoding.** Compress `"aaabbcdddd"` into `"a3b2c1d4"`.

## Debugging exercise

```cpp
std::string_view bad_greeting(std::string name) {
    std::string msg = "Hi, " + name;
    return msg; // BUG: returns a view to a destroyed local string!
}
```

**What is wrong?** `msg` is a local `std::string` that is destroyed as soon as `bad_greeting` returns, leaving the returned `std::string_view` dangling. Return `std::string` by value instead.

## Real-world scenario: log severity filter

A monitoring agent ingests syslog lines formatted as `[LEVEL] message`. Extract the severity tag and count how many `ERROR` and `WARN` entries appear in a batch. Using `std::string_view::substr` avoids allocating temporary strings for every log line when scanning millions of records per minute.

## Suggested extension

Extend `rle_encode` with a companion `rle_decode(std::string_view encoded)` function and verify that `rle_decode(rle_encode(s)) == s` on several test strings including single-character inputs and alternating characters.
""", code=[
    C("B1/B2 solutions: unique elements and vowel counter", r"""
#include <cctype>
#include <iostream>
#include <string>
#include <vector>

bool contains(const std::vector<int>& v, int target) {
    for (int x : v) {
        if (x == target) return true;
    }
    return false;
}

int main() {
    std::vector<int> raw{4, 2, 4, 7, 2, 9};
    std::vector<int> unique;
    for (int x : raw) {
        if (!contains(unique, x)) unique.push_back(x);
    }
    std::cout << "Unique:";
    for (int x : unique) std::cout << ' ' << x;
    std::cout << '\n';

    std::string text = "Modern C++20";
    int vowels = 0;
    for (unsigned char ch : text) {
        char low = static_cast<char>(std::tolower(ch));
        if (low == 'a' || low == 'e' || low == 'i' || low == 'o' || low == 'u') {
            ++vowels;
        }
    }
    std::cout << "Vowels: " << vowels << '\n';
}
""", r"""
Unique: 4 2 7 9
Vowels: 2
""", "Casting to `unsigned char` avoids undefined behaviour in `std::tolower` when `char` is signed on a platform."),
    C("I1/A1 solutions: matrix transpose and run-length encoding", r"""
#include <iostream>
#include <string>
#include <vector>

std::string rle_encode(std::string_view s) {
    if (s.empty()) return {};
    std::string out;
    char cur = s[0];
    int count = 1;
    for (std::size_t i = 1; i < s.size(); ++i) {
        if (s[i] == cur) {
            ++count;
        } else {
            out += cur + std::to_string(count);
            cur = s[i];
            count = 1;
        }
    }
    out += cur + std::to_string(count);
    return out;
}

int main() {
    std::vector<std::vector<int>> m{{1, 2, 3}, {4, 5, 6}};
    std::vector<std::vector<int>> t(3, std::vector<int>(2, 0));
    for (std::size_t r = 0; r < m.size(); ++r) {
        for (std::size_t c = 0; c < m[r].size(); ++c) {
            t[c][r] = m[r][c];
        }
    }
    for (const auto& row : t) {
        std::cout << row[0] << ' ' << row[1] << '\n';
    }
    std::cout << "RLE: " << rle_encode("aaabbcdddd") << '\n';
}
""", r"""
1 4
2 5
3 6
RLE: a3b2c1d4
""", "The 2x3 matrix becomes a 3x2 matrix by swapping indices `t[c][r] = m[r][c]`. Run-length encoding scans once in linear time."),
])

quiz = L("Quiz: Arrays, Vectors and Strings", 20, r"""
## Learning objectives

- Check your understanding of `std::array`, `std::vector`, `std::string`, and `std::string_view`.
""", quiz=[
    Q("mcq", "Which container stores elements contiguously and can grow dynamically at runtime?", 1,
      "`std::vector` manages a contiguous dynamic buffer on the heap; `std::array` has a fixed compile-time size.",
      options=["std::array<int, 10>", "std::vector<int>", "Raw int a[10]", "std::string_view"]),
    Q("mcq", "What is the key difference between `v[i]` and `v.at(i)` on a `std::vector`?", 2,
      "`at(i)` checks bounds and throws `std::out_of_range` when `i >= v.size()`, whereas `v[i]` does not check bounds.",
      options=["v[i] is read-only", "v.at(i) automatically resizes the vector", "v.at(i) performs bounds checking and throws on invalid index", "There is no difference"]),
    Q("truefalse", "Calling `v.reserve(100)` changes `v.size()` to 100.", False,
      "`reserve(100)` only allocates storage capacity; `size()` stays unchanged until elements are inserted or `resize()` is called."),
    Q("output", "What does this snippet print?", 0,
      "`find` returns `std::string::npos` because `'z'` is not in `\"cpp\"`.",
      code=r"""
std::string s = "cpp";
std::cout << (s.find('z') == std::string::npos);
""", options=["1 (or true with boolalpha)", "0", "-1", "Compile error"]),
    Q("short", "Why should you never return a `std::string_view` pointing to a local `std::string` created inside the function?",
      "The local `std::string` is destroyed when the function exits, leaving the returned `std::string_view` dangling.",
      "`std::string_view` does not own memory; it only borrows a pointer and length."),
    Q("debug", "What subtle bug occurs when calling `std::tolower(ch)` directly on a `char` without casting?", 1,
      "Standard `<cctype>` functions expect `unsigned char` (or `EOF`); negative signed `char` values cause undefined behaviour.",
      options=["It skips uppercase ASCII letters", "Negative signed char values cause undefined behaviour", "It modifies the string in place", "It allocates heap memory"]),
    Q("fill", "Which C++20 `std::string` method tests whether a filename ends with `\".cpp\"` without allocating a substring?", "ends_with",
      "`s.ends_with(\".cpp\")` performs a direct suffix comparison in C++20."),
])

assignment = L("Assignment: Gradebook Matrix Processor", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- store and process tabular student records with `std::vector` and `std::string`,
- parse delimited input lines cleanly without fragile hardcoded indices,
- compute per-student averages, per-assessment averages, and letter grades,
- format a clean summary report with zero compiler warnings.

## Input and edge-case notes

Read `n` student lines from standard input, where each line contains `name,score1,score2,score3`. Parse the comma-separated fields using `std::string::find` and `std::stoi`. Verify that each student has three valid scores, compute each student's average to two decimal places, assign a letter grade (`A` >= 90, `B` >= 80, `C` >= 70, `D` >= 60, else `F`), and print the class top scorer at the end.
""", assignment=A(
    "Gradebook Matrix Processor",
    r"""
Write a program that reads a count `n` followed by `n` comma-separated lines `Name,S1,S2,S3` from standard input, computes each student's average and letter grade, computes the class average for each of the 3 quizzes, and prints the top student.
""",
    [
        "Parse each `Name,S1,S2,S3` line using string searching (`find` and `substr`), not external libraries.",
        "Store names in `std::vector<std::string>` and scores in `std::vector<std::array<int, 3>>`.",
        "Print each student's name, average (2 decimal places), and letter grade (`A/B/C/D/F`).",
        "Print the per-quiz class averages across all `n` students.",
        "Identify and print the highest-scoring student by average.",
    ],
    [("Input parsing with std::string", 25), ("Use of std::vector and std::array", 20),
     ("Student averages and letter grades", 25), ("Quiz averages and top student", 15),
     ("Clean structure and zero warnings", 15)],
    ["Use `std::getline(std::cin >> std::ws, line)` after reading `n` so the leftover newline is skipped.",
     "Write a helper function `char letter_grade(double avg)` and a helper `split_csv` function."],
    C("Gradebook reference solution", r"""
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
""", r"""
Asha: avg=91.67 grade=A
Bilal: avg=80.67 grade=B
Clara: avg=67.67 grade=D
Dev: avg=93.67 grade=A
Quiz averages: 82.75, 84.00, 83.50
Top student: Dev (93.67)
""", "Reads 4 comma-separated student lines, stores fixed 3-quiz tuples in `std::array<int, 3>`, computes individual and quiz averages, and prints the top student.",
      stdin="4\nAsha,92,88,95\nBilal,78,84,80\nClara,65,70,68\nDev,96,94,91\n"),
))

MODULE = M("Arrays, Vectors and Strings",
           "std::array, std::vector, capacity vs size, 2D grids, std::string, zero-copy std::string_view and text parsing.",
           [vectors, strings], [practice], [quiz, assignment])

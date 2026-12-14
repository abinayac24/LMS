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

#### Example: B1/B2 solutions: unique elements and vowel counter

```cpp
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
```

Expected output:

```text
Unique: 4 2 7 9
Vowels: 2
```

Casting to `unsigned char` avoids undefined behaviour in `std::tolower` when `char` is signed on a platform.

#### Example: I1/A1 solutions: matrix transpose and run-length encoding

```cpp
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
```

Expected output:

```text
1 4
2 5
3 6
RLE: a3b2c1d4
```

The 2x3 matrix becomes a 3x2 matrix by swapping indices `t[c][r] = m[r][c]`. Run-length encoding scans once in linear time.

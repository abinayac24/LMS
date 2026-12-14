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

#### Example: Searching, slicing and C++20 string checks

```cpp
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
```

Expected output:

```text
File: renderer.cpp (len 12) -> C++ source, ext=.cpp
File: CMakeLists.txt (len 14), ext=.txt
User: asha
```

`rfind` locates the last `/` or `.`. Passing `file` (`std::string`) and `"CMakeLists.txt"` (string literal) to `inspect_filename(std::string_view)` avoids extra heap allocations.

#### Example: Parsing CSV-style records with string_view

```cpp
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
```

Expected output:

```text
0: [CPP-101]
1: [C++ Programming]
2: [64]
3: [Intermediate]
```

Because `record` stays alive until `main` returns, the `std::string_view` slices inside `fields` remain valid and point directly into `record`'s buffer.

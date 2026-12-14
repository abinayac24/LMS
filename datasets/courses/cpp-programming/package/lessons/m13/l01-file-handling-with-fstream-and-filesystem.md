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

#### Example: Writing, reading and inspecting a text file with fstream and filesystem

```cpp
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
```

Expected output:

```text
1: C++20 File I/O
2: Line two
3: Line three
File size bytes: 35
```

Writing inside an inner `{}` block flushes and closes `out` before `in` opens the same file. `fs::temp_directory_path()` avoids cluttering the working directory.

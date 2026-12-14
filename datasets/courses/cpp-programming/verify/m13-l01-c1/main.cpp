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

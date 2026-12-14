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

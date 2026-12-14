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

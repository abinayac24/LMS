#include <iostream>

int* find_value(int* begin, int* end, int target) {
    for (int* p = begin; p != end; ++p) {
        if (*p == target) return p;
    }
    return nullptr;
}

int main() {
    int* buf = new int[3]{10, 20, 30};
    int* grown = new int[5]{};
    for (int i = 0; i < 3; ++i) grown[i] = buf[i];
    grown[3] = 40;
    grown[4] = 50;
    delete[] buf;
    buf = grown;

    if (int* hit = find_value(buf, buf + 5, 30)) {
        *hit = 35;
    }
    for (int i = 0; i < 5; ++i) std::cout << buf[i] << ' ';
    std::cout << '\n';
    delete[] buf;
}

#include <iostream>

struct IntBuffer {
    int* data = nullptr;
    std::size_t size = 0;
    std::size_t capacity = 0;
};

void init(IntBuffer& buf, std::size_t initial_cap) {
    buf.data = new int[initial_cap];
    buf.size = 0;
    buf.capacity = initial_cap;
}

void push(IntBuffer& buf, int value) {
    if (buf.size == buf.capacity) {
        std::size_t new_cap = buf.capacity == 0 ? 2 : buf.capacity * 2;
        int* fresh = new int[new_cap];
        for (std::size_t i = 0; i < buf.size; ++i) fresh[i] = buf.data[i];
        delete[] buf.data;
        buf.data = fresh;
        buf.capacity = new_cap;
        std::cout << "grew capacity -> " << buf.capacity << '\n';
    }
    buf.data[buf.size++] = value;
}

int* at_ptr(IntBuffer& buf, std::size_t idx) {
    return idx < buf.size ? &buf.data[idx] : nullptr;
}

void pop_back(IntBuffer& buf) {
    if (buf.size > 0) --buf.size;
}

void destroy(IntBuffer& buf) {
    delete[] buf.data;
    buf.data = nullptr;
    buf.size = 0;
    buf.capacity = 0;
}

int main() {
    IntBuffer buf;
    init(buf, 2);
    for (int i = 1; i <= 7; ++i) push(buf, i * 10);

    if (int* p = at_ptr(buf, 3)) *p = 999;
    std::cout << "oob null: " << std::boolalpha << (at_ptr(buf, 99) == nullptr) << '\n';

    pop_back(buf);
    std::cout << "size=" << buf.size << " cap=" << buf.capacity << ":";
    for (std::size_t i = 0; i < buf.size; ++i) std::cout << ' ' << buf.data[i];
    std::cout << '\n';

    destroy(buf);
    std::cout << "destroyed: data==null? " << (buf.data == nullptr) << '\n';
}

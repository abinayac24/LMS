## Learning objectives

By the end of this assignment you will be able to:

- manage a raw dynamic heap buffer (`int* data`) alongside its `size` and `capacity`,
- implement safe append, resize-by-doubling, element lookup, and cleanup helpers,
- verify memory hygiene by pairing every `new[]` with `delete[]` and checking bounds.

## Design and edge-case notes

Before learning C++ classes and RAII in Modules 7 and 14, building a small struct-backed dynamic buffer helps you understand exactly how `std::vector` works internally. Maintain `size <= capacity` at all times: start with `capacity = 2`, double capacity whenever `size == capacity`, copy existing elements into the new buffer, free the old buffer with `delete[]`, and always release the final buffer before `main` exits.

## Assignment: Dynamic IntBuffer

Implement a `struct IntBuffer` backed by raw `int* data`, `std::size_t size`, and `std::size_t capacity`, with free helper functions `init`, `push`, `at_ptr`, `pop_back`, and `destroy`. Demonstrate growing from capacity 2 through 7 pushes, mutating an element through `at_ptr`, and destroying the buffer cleanly.

### Requirements

1. Define `struct IntBuffer { int* data; std::size_t size; std::size_t capacity; };`.
2. Implement `init(IntBuffer&, std::size_t initial_cap)` allocating with `new int[cap]`.
3. Implement `push(IntBuffer&, int value)` that doubles capacity when `size == capacity`, copies old values, and calls `delete[]` on the old buffer.
4. Implement `int* at_ptr(IntBuffer&, std::size_t idx)` returning `&buf.data[idx]` if `idx < buf.size`, else `nullptr`.
5. Implement `destroy(IntBuffer&)` calling `delete[] buf.data` and resetting `data = nullptr`, `size = 0`, `capacity = 0`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Buffer struct and initialization | 15 |
| Doubling growth without leaks | 30 |
| Bounds-checked pointer lookup | 20 |
| Pop and clean destruction | 20 |
| Zero compiler warnings and clean output | 15 |

### Hints

- Check `if (buf.size == buf.capacity)` before writing `buf.data[buf.size++] = value;`.
- Remember `std::size_t new_cap = buf.capacity == 0 ? 2 : buf.capacity * 2;`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Dynamic IntBuffer reference solution

```cpp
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
```

Expected output:

```text
grew capacity -> 4
grew capacity -> 8
oob null: true
size=6 cap=8: 10 20 30 999 50 60
destroyed: data==null? true
```

Demonstrates manual heap doubling (2 -> 4 -> 8), bounds-checked pointer access, pop_back, and clean deallocation.

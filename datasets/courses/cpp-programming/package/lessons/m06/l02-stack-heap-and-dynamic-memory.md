## Learning objectives

By the end of this lesson you will be able to:

- contrast automatic (stack) storage duration with dynamic (heap) storage duration,
- allocate and deallocate single objects and arrays with `new`/`delete` and `new[]`/`delete[]`,
- identify memory leaks, double frees, mismatched `delete`/`delete[]`, and dangling pointers,
- explain why `std::vector` and smart pointers (Module 14) should manage dynamic memory instead of raw `new`.

## Stack vs Heap

Local variables inside functions live on the **stack**: they are created fast when execution enters a block and destroyed automatically when leaving it. However, stack size is limited (typically a few megabytes) and stack objects cannot outlive their scope.

The **heap** (free store) lets you allocate objects whose size or lifetime is decided at runtime. In low-level C++, `new` allocates on the heap and returns a pointer, and `delete` returns that memory to the runtime.

| Aspect | Stack | Heap (`new` / `delete`) |
|---|---|---|
| Lifetime | Automatic (block scope) | Manual until `delete` (or smart pointer cleanup) |
| Allocation speed | Very fast (stack pointer move) | Slower (allocator bookkeeping) |
| Size limit | Small (a few MB) | Large (system RAM) |
| Risk | Stack overflow on deep recursion | Leaks, double-free, use-after-free |

## Why raw new/delete is discouraged in modern C++

If an early `return` or exception happens between `new` and `delete`, the memory leaks. If you allocate an array with `new int[n]` you must pair it with `delete[]`, never `delete`. Forgetting either rule produces undefined behaviour. Therefore, modern C++ uses `std::vector` for dynamic arrays and `std::unique_ptr` / `std::shared_ptr` (Module 14) for single heap objects. Learning raw `new`/`delete` now prepares you to read legacy code and understand what smart pointers automate under the hood.

#### Example: Manual new/delete and setting pointers to nullptr

```cpp
#include <iostream>

int main() {
    int* single = new int(42);
    std::cout << "Heap int: " << *single << '\n';
    delete single;
    single = nullptr;

    std::size_t n = 4;
    int* arr = new int[n];
    for (std::size_t i = 0; i < n; ++i) {
        arr[i] = static_cast<int>((i + 1) * 100);
    }
    int sum = 0;
    for (std::size_t i = 0; i < n; ++i) sum += arr[i];
    std::cout << "Heap array sum: " << sum << '\n';

    delete[] arr;
    arr = nullptr;
}
```

Expected output:

```text
Heap int: 42
Heap array sum: 1000
```

Every `new` is paired with `delete`, and `new[]` is paired with `delete[]`. Resetting freed pointers to `nullptr` prevents accidental double-free (`delete nullptr` is a safe no-op).

#### Example: Const correctness with pointers

```cpp
#include <iostream>

int main() {
    int a = 5;
    int b = 10;

    const int* ptr_to_const = &a;   // value read-only, pointer can move
    std::cout << *ptr_to_const << ' ';
    ptr_to_const = &b;
    std::cout << *ptr_to_const << '\n';

    int* const const_ptr = &a;      // pointer fixed, value writable
    *const_ptr = 99;
    std::cout << "a is now " << a << '\n';
}
```

Expected output:

```text
5 10
a is now 99
```

Read declarations right-to-left: `const int*` is a pointer to a constant `int`; `int* const` is a constant pointer to a mutable `int`.

from h import L, C, Q, A, M
from links import links

refs_ptrs = L("References and Pointers", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what a memory address is and inspect addresses with the address-of operator `&`,
- declare and use lvalue references (`T&` and `const T&`) as function parameters and aliases,
- declare, dereference (`*`), and safely check pointers (`nullptr`),
- choose cleanly between passing by value, `const&`, `&`, and pointer.

## References: aliases to existing objects

A reference (`int& r = x;`) is **another name for an existing variable**. It must be initialized when declared, cannot be `null`, and cannot be reseated to refer to another object later.

Passing large objects like `std::vector` or `std::string` by `const T&` gives you both speed (no copy) and safety (cannot modify the caller's data). Passing by `T&` lets a helper function intentionally update the caller's variable (such as `swap_ints(a, b)`).

## Pointers: variables that hold addresses

A pointer (`int* p = &x;`) stores the **memory address** of another object (or `nullptr` if it points to nothing). Unlike a reference, a pointer:
- can be `nullptr` ("no object"),
- can be reassigned to point elsewhere,
- must be dereferenced with `*p` (or `p->member` for structs/classes) to read or write the target.

Always initialize pointers (`int* p = nullptr;`) and check `if (p != nullptr)` (or `if (p)`) before dereferencing. Dereferencing `nullptr` triggers undefined behaviour and usually crashes the process immediately.

## Real-world application and common mistakes

Pointers and references appear everywhere in systems code: non-owning optional search results return `const T*` (`nullptr` when absent), while mutating helpers accept `T&`. Avoid returning a reference or pointer to a local stack variable (dangling reference/pointer), never leave a pointer uninitialized, and declare one pointer per line (`int* p = nullptr;`) so you don't accidentally declare a non-pointer in `int* a, b;`.
""", code=[
    C("References and nullable search pointers", r"""
#include <iostream>
#include <string>
#include <vector>

void swap_ints(int& a, int& b) {
    int tmp = a;
    a = b;
    b = tmp;
}

const std::string* find_first_long(const std::vector<std::string>& words, std::size_t min_len) {
    for (const std::string& w : words) {
        if (w.size() >= min_len) return &w;
    }
    return nullptr;
}

int main() {
    int x = 10, y = 25;
    int& alias = x;
    alias = 15;
    std::cout << "x=" << x << " y=" << y << '\n';
    swap_ints(x, y);
    std::cout << "after swap: x=" << x << " y=" << y << '\n';

    std::vector<std::string> items{"hi", "cpp", "systems", "ok"};
    if (const std::string* found = find_first_long(items, 5)) {
        std::cout << "found: " << *found << " (len " << found->size() << ")\n";
    }
    const std::string* missing = find_first_long(items, 20);
    std::cout << "missing is null: " << std::boolalpha << (missing == nullptr) << '\n';
}
""", r"""
x=15 y=25
after swap: x=25 y=15
found: systems (len 7)
missing is null: true
""", "`alias` modifies `x` directly because it is an alias. `find_first_long` returns a non-owning pointer into the caller's vector, or `nullptr` if no match exists."),
    C("Pointer arithmetic on contiguous buffers", r"""
#include <array>
#include <iostream>

int sum_range(const int* begin, const int* end) {
    int total = 0;
    for (const int* p = begin; p != end; ++p) {
        total += *p;
    }
    return total;
}

int main() {
    std::array<int, 5> nums{10, 20, 30, 40, 50};
    const int* start = nums.data();
    const int* finish = start + nums.size();
    std::cout << "Total: " << sum_range(start, finish) << '\n';
    std::cout << "Middle three: " << sum_range(start + 1, finish - 1) << '\n';
}
""", r"""
Total: 150
Middle three: 90
""", "`p != end` and `++p` step one `int` at a time through contiguous memory; `end` points one past the last element, matching C++ iterator conventions."),
], links=links("reference", "pointer"))

dyn_mem = L("Stack, Heap and Dynamic Memory", 45, r"""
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
""", code=[
    C("Manual new/delete and setting pointers to nullptr", r"""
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
""", r"""
Heap int: 42
Heap array sum: 1000
""", "Every `new` is paired with `delete`, and `new[]` is paired with `delete[]`. Resetting freed pointers to `nullptr` prevents accidental double-free (`delete nullptr` is a safe no-op)."),
    C("Const correctness with pointers", r"""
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
""", r"""
5 10
a is now 99
""", "Read declarations right-to-left: `const int*` is a pointer to a constant `int`; `int* const` is a constant pointer to a mutable `int`."),
], links=links("new", "pointer"))

practice = L("Practice: Pointers, References and Memory", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write functions using reference parameters to return multiple computed results,
- safely traverse and mutate arrays using pointers without stepping out of bounds,
- audit manual `new[]`/`delete[]` code to eliminate leaks and dangling pointers.

## Beginner

**B1. Min-max via references.** Write `void min_max(const std::vector<int>& v, int& out_min, int& out_max)` and test it on `{8, 3, 15, 2, 11}`.

**B2. Safe increment.** Write `bool try_increment(int* p)` that adds 1 to `*p` and returns `true` when `p != nullptr`, or returns `false` safely when `p == nullptr`.

## Intermediate

**I1. In-place array reversal with two pointers.** Reverse a `std::array<int, 6>` using `int* left` and `int* right` pointers moving toward the middle.

**I2. Dynamic buffer resize.** Allocate a `new int[3]` array `{10, 20, 30}`, grow it manually into a `new int[5]` array `{10, 20, 30, 40, 50}`, free the old buffer, print all 5 elements, and free the new buffer.

## Advanced

**A1. Linear search returning pointer.** Implement `int* find_value(int* begin, int* end, int target)` that returns a pointer to the first matching element so the caller can overwrite it, or `nullptr` if absent.

## Debugging exercise

```cpp
int* make_five() {
    int x = 5;
    return &x; // BUG: x dies when make_five returns
}
```

**What is wrong?** `x` is a local variable on the stack; its lifetime ends when `make_five` returns. Dereferencing the returned pointer in the caller is undefined behaviour. Return `int` by value (or allocate dynamically with a smart pointer if heap lifetime is actually needed).

## Real-world scenario: telemetry packet parser

Embedded firmware delivers sensor frames as raw `const unsigned char*` byte buffers plus a length. Writing a bounds-checked `read_u16` helper that takes `(const unsigned char* data, std::size_t len, std::size_t offset, unsigned int& out)` prevents buffer over-reads on malformed packets.
""", code=[
    C("B1/B2/I1 solutions: references and two-pointer reversal", r"""
#include <array>
#include <iostream>
#include <vector>

void min_max(const std::vector<int>& v, int& out_min, int& out_max) {
    out_min = out_max = v[0];
    for (int x : v) {
        if (x < out_min) out_min = x;
        if (x > out_max) out_max = x;
    }
}

bool try_increment(int* p) {
    if (!p) return false;
    ++(*p);
    return true;
}

int main() {
    int lo = 0, hi = 0;
    min_max({8, 3, 15, 2, 11}, lo, hi);
    std::cout << "min=" << lo << " max=" << hi << '\n';

    int v = 41;
    std::cout << std::boolalpha << try_increment(&v) << " v=" << v
              << ", null=" << try_increment(nullptr) << '\n';

    std::array<int, 6> a{1, 2, 3, 4, 5, 6};
    int* left = a.data();
    int* right = a.data() + a.size() - 1;
    while (left < right) {
        int tmp = *left;
        *left = *right;
        *right = tmp;
        ++left;
        --right;
    }
    for (int x : a) std::cout << x << ' ';
    std::cout << '\n';
}
""", r"""
min=2 max=15
true v=42, null=false
6 5 4 3 2 1 
""", "`try_increment` checks `if (!p)` before dereferencing `*p`. The two-pointer reversal swaps inward until `left >= right`."),
    C("I2/A1 solutions: manual resize and mutable search pointer", r"""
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
""", r"""
10 20 35 40 50 
""", "After copying to `grown`, the old `buf` is released with `delete[]` before reassigning `buf = grown` so there is no leak."),
])

quiz = L("Quiz: References, Pointers and Dynamic Memory", 20, r"""
## Learning objectives

- Assess your understanding of references, pointers, `nullptr`, constness, and dynamic allocation.
""", quiz=[
    Q("mcq", "Which property distinguishes a C++ reference from a raw pointer?", 2,
      "A reference must bind to a valid object at initialization and cannot be reseated to another object or set to null.",
      options=["A reference can be null", "A reference uses -> to access members", "A reference must be initialized and cannot be reseated", "A reference always lives on the heap"]),
    Q("mcq", "How must memory allocated with `int* a = new int[10];` be freed?", 1,
      "Array allocations with `new[]` must always be matched with `delete[]`.",
      options=["delete a;", "delete[] a;", "free(a);", "a = nullptr;"]),
    Q("truefalse", "Calling `delete p;` when `p` is `nullptr` causes undefined behaviour.", False,
      "The C++ standard guarantees that `delete nullptr;` and `delete[] nullptr;` are harmless no-ops."),
    Q("output", "What does this code print?", 1,
      "`p` points to `x`, and `*p = 20` overwrites `x`.",
      code=r"""
int x = 10;
int* p = &x;
int& r = x;
*p = 20;
std::cout << r;
""", options=["10", "20", "Memory address of x", "Compile error"]),
    Q("short", "Why is returning a pointer to a local variable from a function a serious bug?",
      "The local variable is destroyed when the function returns, so the returned pointer dangles and points to invalid stack memory.",
      "Using a dangling pointer causes undefined behaviour and corrupts data or crashes."),
    Q("mcq", "What does `const int* p` declare?", 0,
      "Reading right-to-left: `p` is a mutable pointer to a `const int` — you can reassign `p`, but cannot modify `*p`.",
      options=["A mutable pointer to a constant int", "A constant pointer to a mutable int", "A constant pointer to a constant int", "A reference to a constant int"]),
    Q("debug", "What is wrong with `int* a, b;` when the author expects two `int` pointers?", 2,
      "The `*` binds to the declarator `a`, not the base type `int`, so `b` is a plain `int`.",
      options=["Both a and b are uninitialized references", "a is an int and b is a pointer", "a is an int* pointer, while b is a plain int", "It does not compile in C++20"]),
])

assignment = L("Assignment: Dynamic IntBuffer", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- manage a raw dynamic heap buffer (`int* data`) alongside its `size` and `capacity`,
- implement safe append, resize-by-doubling, element lookup, and cleanup helpers,
- verify memory hygiene by pairing every `new[]` with `delete[]` and checking bounds.

## Design and edge-case notes

Before learning C++ classes and RAII in Modules 7 and 14, building a small struct-backed dynamic buffer helps you understand exactly how `std::vector` works internally. Maintain `size <= capacity` at all times: start with `capacity = 2`, double capacity whenever `size == capacity`, copy existing elements into the new buffer, free the old buffer with `delete[]`, and always release the final buffer before `main` exits.
""", assignment=A(
    "Dynamic IntBuffer",
    r"""
Implement a `struct IntBuffer` backed by raw `int* data`, `std::size_t size`, and `std::size_t capacity`, with free helper functions `init`, `push`, `at_ptr`, `pop_back`, and `destroy`. Demonstrate growing from capacity 2 through 7 pushes, mutating an element through `at_ptr`, and destroying the buffer cleanly.
""",
    [
        "Define `struct IntBuffer { int* data; std::size_t size; std::size_t capacity; };`.",
        "Implement `init(IntBuffer&, std::size_t initial_cap)` allocating with `new int[cap]`.",
        "Implement `push(IntBuffer&, int value)` that doubles capacity when `size == capacity`, copies old values, and calls `delete[]` on the old buffer.",
        "Implement `int* at_ptr(IntBuffer&, std::size_t idx)` returning `&buf.data[idx]` if `idx < buf.size`, else `nullptr`.",
        "Implement `destroy(IntBuffer&)` calling `delete[] buf.data` and resetting `data = nullptr`, `size = 0`, `capacity = 0`.",
    ],
    [("Buffer struct and initialization", 15), ("Doubling growth without leaks", 30),
     ("Bounds-checked pointer lookup", 20), ("Pop and clean destruction", 20),
     ("Zero compiler warnings and clean output", 15)],
    ["Check `if (buf.size == buf.capacity)` before writing `buf.data[buf.size++] = value;`.",
     "Remember `std::size_t new_cap = buf.capacity == 0 ? 2 : buf.capacity * 2;`."],
    C("Dynamic IntBuffer reference solution", r"""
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
""", r"""
grew capacity -> 4
grew capacity -> 8
oob null: true
size=6 cap=8: 10 20 30 999 50 60
destroyed: data==null? true
""", "Demonstrates manual heap doubling (2 -> 4 -> 8), bounds-checked pointer access, pop_back, and clean deallocation."),
))

MODULE = M("References, Pointers and Dynamic Memory",
           "Memory addresses, references, pointers and nullptr, const correctness, stack vs heap and manual new/delete.",
           [refs_ptrs, dyn_mem], [practice], [quiz, assignment])

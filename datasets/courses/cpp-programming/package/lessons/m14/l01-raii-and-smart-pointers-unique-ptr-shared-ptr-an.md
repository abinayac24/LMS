## Learning objectives

By the end of this lesson you will be able to:

- explain **RAII** (Resource Acquisition Is Initialization) and why it eliminates resource leaks,
- manage exclusive heap ownership with `std::unique_ptr` and `std::make_unique`,
- share ownership with `std::shared_ptr` / `std::make_shared` and break reference cycles with `std::weak_ptr`,
- follow the modern C++ rule: **zero raw owning `new`/`delete` in application code**.

## RAII: tying resource lifetime to object scope

In C++, acquiring a resource (heap memory, file handle, mutex lock, socket) inside a constructor and releasing it inside the destructor guarantees cleanup on every exit path — normal return, early `return`, or thrown exception.

## Smart pointers in `<memory>`

| Pointer | Ownership | Cost | When to use |
|---|---|---|---|
| `std::unique_ptr<T>` | Exclusive (move-only, cannot copy) | Zero overhead over raw `T*` | Default choice for dynamic ownership & polymorphic objects |
| `std::shared_ptr<T>` | Shared (atomic reference count) | Control block + atomic inc/dec | Multiple independent owners with unpredictable last survivor |
| `std::weak_ptr<T>` | Non-owning observer of `shared_ptr` | Requires `.lock()` to access | Caches, parent back-pointers (prevents reference cycles!) |

## Common mistakes

- Passing `std::unique_ptr<T>` by value when a function only needs to *use* the object — pass `T&` or `const T&` (or `T*` if nullable) instead!
- Using `std::shared_ptr` everywhere out of habit; default to `std::unique_ptr` and promote only when shared ownership is genuinely needed.
- Creating a parent/child cycle with `shared_ptr` in both directions (memory never reaches ref-count 0 and leaks forever); make the back-pointer a `weak_ptr`.

#### Example: unique_ptr, shared_ptr and breaking cycles with weak_ptr

```cpp
#include <iostream>
#include <memory>
#include <string>

struct Resource {
    std::string name;
    explicit Resource(std::string n) : name(std::move(n)) {
        std::cout << "+ acquire " << name << '\n';
    }
    ~Resource() { std::cout << "- release " << name << '\n'; }
};

struct Node {
    std::string label;
    std::shared_ptr<Node> next;
    std::weak_ptr<Node> parent; // weak_ptr avoids cycle leak!
    explicit Node(std::string l) : label(std::move(l)) {}
    ~Node() { std::cout << "~Node " << label << '\n'; }
};

int main() {
    auto u = std::make_unique<Resource>("Config");
    auto u2 = std::move(u);
    std::cout << "u is null after move: " << std::boolalpha << (u == nullptr) << '\n';

    auto root = std::make_shared<Node>("root");
    auto child = std::make_shared<Node>("child");
    root->next = child;
    child->parent = root;

    std::cout << "root use_count: " << root.use_count() << '\n';
    if (auto locked = child->parent.lock()) {
        std::cout << "child parent: " << locked->label << '\n';
    }
}
```

Expected output:

```text
+ acquire Config
u is null after move: true
root use_count: 1
child parent: root
~Node root
~Node child
- release Config
```

`u` transfers exclusive ownership to `u2` via `std::move`. Because `child->parent` is a `std::weak_ptr`, `root.use_count()` stays `1` and both nodes are cleanly destroyed at the end of `main`.

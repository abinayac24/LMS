## Learning objectives

By the end of this lesson you will be able to:

- distinguish lvalues (named objects with identity) from rvalues (temporary/expiring values),
- explain how `std::move` enables stealing resources instead of deep-copying them,
- apply the **Rule of Zero** (prefer standard members like `std::vector` and `std::unique_ptr`) and **Rule of Five** (for custom resource-owning classes).

## Move semantics in a nutshell

Copying a `std::vector<int>` with a million elements allocates a new buffer and copies every integer. **Moving** simply transfers the internal pointer and size to the destination and leaves the source empty — constant $O(1)$ time!

`std::move(x)` does not actually move bytes by itself: it casts `x` into an rvalue reference (`T&&`), giving the receiver permission to steal `x`'s resources. After `b = std::move(a)`, `a` is in a **valid but unspecified** state (safe to destroy or reassign, do not assume its value).

## The Rule of Zero vs Rule of Five

- **Rule of Zero (95% of classes):** Compose your class out of `std::string`, `std::vector`, and `std::unique_ptr` and write **no** custom destructor, copy constructor, copy assignment, move constructor, or move assignment. The compiler generates the optimal versions automatically!
- **Rule of Five:** If you ever write a custom destructor to manage a raw handle directly, you must explicitly define or `= default` / `= delete` all five special members (copy ctor, copy assign, move ctor, move assign, destructor).

## Real-world application and common mistakes

Moving large buffers, file handles, and `std::unique_ptr` tasks across threads or containers eliminates expensive allocations. Avoid writing `return std::move(local_var);` in a function returning by value — it blocks the compiler's Named Return Value Optimization (NRVO)! Plain `return local_var;` already constructs directly in the caller or moves automatically.

#### Example: Rule of Five custom Buffer with move tracking

```cpp
#include <algorithm>
#include <iostream>
#include <utility>

class OwnedBuffer {
public:
    explicit OwnedBuffer(std::size_t n) : size_(n), data_(n ? new int[n]{} : nullptr) {}
    ~OwnedBuffer() { delete[] data_; }

    OwnedBuffer(const OwnedBuffer& other)
        : size_(other.size_), data_(other.size_ ? new int[other.size_] : nullptr) {
        std::copy(other.data_, other.data_ + size_, data_);
        std::cout << "[copy ctor]\n";
    }
    OwnedBuffer& operator=(const OwnedBuffer& other) {
        if (this != &other) {
            OwnedBuffer tmp(other);
            swap(tmp);
        }
        return *this;
    }

    OwnedBuffer(OwnedBuffer&& other) noexcept
        : size_(std::exchange(other.size_, 0)), data_(std::exchange(other.data_, nullptr)) {
        std::cout << "[move ctor]\n";
    }
    OwnedBuffer& operator=(OwnedBuffer&& other) noexcept {
        if (this != &other) {
            delete[] data_;
            size_ = std::exchange(other.size_, 0);
            data_ = std::exchange(other.data_, nullptr);
        }
        return *this;
    }

    void swap(OwnedBuffer& other) noexcept {
        std::swap(size_, other.size_);
        std::swap(data_, other.data_);
    }
    std::size_t size() const noexcept { return size_; }

private:
    std::size_t size_;
    int* data_;
};

int main() {
    OwnedBuffer a(100);
    OwnedBuffer b = a;              // copy
    OwnedBuffer c = std::move(a);   // move
    std::cout << "a.size=" << a.size() << " b.size=" << b.size() << " c.size=" << c.size() << '\n';
}
```

Expected output:

```text
[copy ctor]
[move ctor]
a.size=0 b.size=100 c.size=100
```

`std::exchange(other.data_, nullptr)` transfers the pointer and nulls out the moved-from object in one clean expression. Notice both move operations are `noexcept`.

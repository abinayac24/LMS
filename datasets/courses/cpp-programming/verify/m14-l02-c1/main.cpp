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

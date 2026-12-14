## Learning objectives

By the end of this assignment you will be able to:

- build a reusable class template parameterized by both element type `T` and compile-time capacity `N`,
- overload `operator[]`, `operator==`, and `operator<<` for ergonomic inspection and testing,
- enforce safe bounds and full/empty preconditions without leaking memory.

## Design and edge-case notes

Unlike the `RingBuffer` in Module 6 that overwrote older elements, a bounded `RingQueue<T, N>` behaves as a FIFO queue: `enqueue` returns `false` when full (`count == N`), and `dequeue` throws `std::underflow_error` when empty. Two queues are equal (`==`) if they have the same `size()` and matching elements in logical FIFO order, even if their internal `head_` indices differ because of wrap-around!

## Assignment: Generic RingQueue<T, N> with Operators

Implement `template <typename T, std::size_t N> class RingQueue` supporting `enqueue`, `dequeue`, `size`, `empty`, `full`, `operator[]` (logical index 0 = oldest item), `operator==`, and `operator<<`, and test wrap-around equality with `int` and `std::string`.

### Requirements

1. Use `std::array<T, N>` internally with `head_`, `tail_`, and `count_` indices.
2. `enqueue(const T&)` returns `false` when `full()`, else stores at `tail_` and wraps modulo `N`.
3. `dequeue()` throws `std::underflow_error` when `empty()`, else returns oldest item and advances `head_`.
4. `operator[](std::size_t i) const` accesses `(head_ + i) % N` (throw `std::out_of_range` if `i >= count_`).
5. Overload `operator==` and `operator<<` using logical FIFO order so wrapped queues compare equal properly.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Template design and wrap-around indexing | 30 |
| Bounds and empty/full safety | 20 |
| Logical-order operator[] and operator== | 25 |
| Stream operator<< | 15 |
| Clean tests with two element types | 10 |

### Hints

- Because `RingQueue` is a template, test wrap-around equality by pushing 4 items, popping 2, pushing 2 more, and comparing with a fresh queue containing the same logical sequence.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: RingQueue template reference solution

```cpp
#include <array>
#include <iostream>
#include <stdexcept>
#include <string>

template <typename T, std::size_t N>
class RingQueue {
public:
    bool empty() const { return count_ == 0; }
    bool full() const { return count_ == N; }
    std::size_t size() const { return count_; }

    bool enqueue(const T& item) {
        if (full()) return false;
        buf_[tail_] = item;
        tail_ = (tail_ + 1) % N;
        ++count_;
        return true;
    }

    T dequeue() {
        if (empty()) throw std::underflow_error("RingQueue is empty");
        T item = buf_[head_];
        head_ = (head_ + 1) % N;
        --count_;
        return item;
    }

    const T& operator[](std::size_t idx) const {
        if (idx >= count_) throw std::out_of_range("index out of range");
        return buf_[(head_ + idx) % N];
    }

    friend bool operator==(const RingQueue& a, const RingQueue& b) {
        if (a.count_ != b.count_) return false;
        for (std::size_t i = 0; i < a.count_; ++i) {
            if (a[i] != b[i]) return false;
        }
        return true;
    }

    friend std::ostream& operator<<(std::ostream& os, const RingQueue& q) {
        os << '[';
        for (std::size_t i = 0; i < q.count_; ++i) {
            if (i > 0) os << ", ";
            os << q[i];
        }
        return os << ']';
    }

private:
    std::array<T, N> buf_{};
    std::size_t head_ = 0;
    std::size_t tail_ = 0;
    std::size_t count_ = 0;
};

int main() {
    RingQueue<int, 4> q1, q2;
    for (int x : {1, 2, 3, 4}) q1.enqueue(x);
    std::cout << "full push 5: " << std::boolalpha << q1.enqueue(5) << '\n';
    std::cout << "dequeued: " << q1.dequeue() << ", " << q1.dequeue() << '\n';
    q1.enqueue(5);
    q1.enqueue(6);

    for (int x : {3, 4, 5, 6}) q2.enqueue(x);
    std::cout << "q1 = " << q1 << ", q2 = " << q2 << ", equal? " << (q1 == q2) << '\n';

    RingQueue<std::string, 3> jobs;
    jobs.enqueue("build");
    jobs.enqueue("test");
    std::cout << "jobs = " << jobs << ", top = " << jobs[0] << '\n';
}
```

Expected output:

```text
full push 5: false
dequeued: 1, 2
q1 = [3, 4, 5, 6], q2 = [3, 4, 5, 6], equal? true
jobs = [build, test], top = build
```

Verifies FIFO wrap-around, capacity rejection, logical indexing, and equality across differently aligned internal buffers.

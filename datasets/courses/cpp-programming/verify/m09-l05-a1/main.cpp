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

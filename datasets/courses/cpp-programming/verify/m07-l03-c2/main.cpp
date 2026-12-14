#include <array>
#include <iostream>

class RingBuffer4 {
public:
    void push(int v) {
        data_[head_] = v;
        head_ = (head_ + 1) % 4;
        if (count_ < 4) ++count_;
    }
    int sum() const {
        int s = 0;
        for (std::size_t i = 0; i < count_; ++i) s += data_[i];
        return s;
    }
    std::size_t size() const { return count_; }
private:
    std::array<int, 4> data_{};
    std::size_t head_ = 0;
    std::size_t count_ = 0;
};

int main() {
    RingBuffer4 rb;
    for (int x : {10, 20, 30, 40, 50}) rb.push(x);
    std::cout << "size=" << rb.size() << " sum=" << rb.sum() << '\n';
}

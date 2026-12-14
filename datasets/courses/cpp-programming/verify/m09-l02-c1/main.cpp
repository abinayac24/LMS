#include <array>
#include <concepts>
#include <iostream>
#include <stdexcept>
#include <string>

template <typename T>
concept Numeric = std::integral<T> || std::floating_point<T>;

template <Numeric T>
T sum_array(const T* data, std::size_t n) {
    T acc{};
    for (std::size_t i = 0; i < n; ++i) acc += data[i];
    return acc;
}

template <typename T, std::size_t Cap>
class FixedStack {
public:
    bool push(const T& item) {
        if (top_ == Cap) return false;
        buf_[top_++] = item;
        return true;
    }
    T pop() {
        if (top_ == 0) throw std::underflow_error("empty stack");
        return buf_[--top_];
    }
    std::size_t size() const { return top_; }
private:
    std::array<T, Cap> buf_{};
    std::size_t top_ = 0;
};

int main() {
    int ints[]{2, 4, 6, 8};
    double dbls[]{1.5, 2.5, 3.0};
    std::cout << "int sum: " << sum_array(ints, 4) << '\n';
    std::cout << "double sum: " << sum_array(dbls, 3) << '\n';

    FixedStack<std::string, 3> st;
    st.push("first");
    st.push("second");
    std::cout << "popped: " << st.pop() << ", remaining: " << st.size() << '\n';
}

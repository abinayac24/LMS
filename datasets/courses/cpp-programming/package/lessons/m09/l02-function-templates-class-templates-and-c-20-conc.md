## Learning objectives

By the end of this lesson you will be able to:

- write generic function templates and class templates parameterized by types and non-type values,
- explain template instantiation and why template definitions normally live in header files,
- constrain template parameters with C++20 `concepts` (`requires`) for clear compiler errors,
- avoid unnecessary template bloat by checking whether ordinary overloading or interfaces suffice.

## Generic programming with templates

A template is a blueprint the compiler stamps out at compile time for each concrete type you use. Unlike runtime polymorphism (`virtual`), templates have **zero virtual-call overhead** and work even with built-in types like `int` and `double`.

```cpp
template <typename T>
T clamp_val(const T& val, const T& lo, const T& hi) {
    return val < lo ? lo : (hi < val ? hi : val);
}
```

You can also parameterize on compile-time integers (`template <typename T, std::size_t N> class FixedStack`), just like `std::array<T, N>`.

## Readable constraints with C++20 concepts

Unconstrained templates can emit walls of confusing error messages when someone passes an incompatible type. C++20 `concepts` (in `<concepts>`) let you state requirements right in the signature:

```cpp
template <std::integral T>
T gcd_euclid(T a, T b) { ... }
```

If someone passes a `double` or `std::string`, the compiler immediately reports that the `std::integral` constraint was not satisfied.

## Real-world application and common mistakes

Every container and algorithm in the C++ Standard Library (`std::vector`, `std::sort`, `std::unique_ptr`) is a template. Generic libraries like fmt, nlohmann/json, and Eigen combine templates with C++20 concepts to achieve high performance alongside clear API diagnostics. Always keep template implementations in headers (`.hpp`) so every translation unit that instantiates them can see the full definition, and prefer concept constraints (`std::integral`, `std::totally_ordered`, or domain concepts) over unconstrained `typename T` whenever your template assumes specific operations.

#### Example: Generic FixedStack<T, N> and C++20 concept-constrained sum

```cpp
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
```

Expected output:

```text
int sum: 20
double sum: 7
popped: second, remaining: 1
```

`Numeric` combines standard concepts `std::integral` and `std::floating_point`. `FixedStack<std::string, 3>` uses both a type parameter `T` and a compile-time size parameter `Cap`.

## Learning objectives

By the end of this practice lesson you will be able to:

- overload stream, equality, and arithmetic operators for custom value types,
- build reusable function and class templates with C++20 concept constraints,
- troubleshoot template type deduction and operator return-type bugs.

## Beginner

**B1. Generic `min_of`.** Write a function template `min_of(a, b)` constrained so `a < b` must be valid, and test it on `int`, `double`, and `std::string`.

## Intermediate

**I1. Duration type.** Create `struct Duration { int seconds; }` with `operator+`, `operator<=> = default`, and `operator<<` formatting `MM:SS`.

**I2. Generic `Pair<A, B>` with structured output.** Write a class template `Pair<A, B>` with `first()`, `second()`, and `operator==`.

## Advanced

**A1. Generic `Matrix2x2<T>`.** Implement a `Matrix2x2<T>` template constrained with `Numeric` supporting `operator+`, `operator*` (matrix product), and `operator<<`.

## Debugging exercise

```cpp
template <typename T>
T add(T a, T b) { return a + b; }

int main() {
    // add(3, 4.5); // Compile error: conflicting deduced types for T (int vs double)!
}
```

**What is wrong?** Template argument deduction does not perform implicit conversions across distinct parameter types (`int` and `double` cannot both be `T`). Either call `add<double>(3, 4.5)` or use two type parameters `template <typename A, typename B> auto add(A a, B b)`.

## Real-world scenario: unit-safe engineering quantities

Aerospace and robotics codebases wrap `double` values in distinct types (`Meters`, `Seconds`) with overloaded `+`, `-`, and `<=>` so adding a distance to a time fails at compile time instead of crashing a spacecraft. Strong typing via small value wrappers costs zero runtime instructions under optimization.

## Self-check extension

Add an `operator*=(int factor)` and non-member `operator*(Duration, int)` to `Duration`, and check that `Duration{45} * 2` prints `1:30`.

#### Example: I1/B1 solutions: Duration operators and constrained min_of

```cpp
#include <compare>
#include <concepts>
#include <iomanip>
#include <iostream>
#include <string>

template <std::totally_ordered T>
const T& min_of(const T& a, const T& b) {
    return a < b ? a : b;
}

struct Duration {
    int seconds = 0;
    auto operator<=>(const Duration&) const = default;
    friend Duration operator+(Duration a, Duration b) { return {a.seconds + b.seconds}; }
    friend std::ostream& operator<<(std::ostream& os, Duration d) {
        return os << (d.seconds / 60) << ':' << std::setw(2) << std::setfill('0') << (d.seconds % 60);
    }
};

int main() {
    std::cout << min_of(9, 4) << ' ' << min_of(std::string("pear"), std::string("apple")) << '\n';
    Duration d1{95}, d2{140};
    Duration sum = d1 + d2;
    std::cout << d1 << " + " << d2 << " = " << sum << " (d1 < d2: "
              << std::boolalpha << (d1 < d2) << ")\n";
}
```

Expected output:

```text
4 apple
1:35 + 2:20 = 3:55 (d1 < d2: true)
```

`std::totally_ordered` ensures `T` supports comparisons. Note saving/restoring stream fill flags isn't needed here since `setfill('0')` only formats the 2-digit seconds.

#### Example: A1 solution: Matrix2x2<T> template

```cpp
#include <array>
#include <concepts>
#include <iostream>

template <typename T>
concept Numeric = std::integral<T> || std::floating_point<T>;

template <Numeric T>
struct Matrix2x2 {
    std::array<T, 4> m{}; // row-major: [0,1; 2,3]

    friend Matrix2x2 operator+(const Matrix2x2& a, const Matrix2x2& b) {
        return {{a.m[0] + b.m[0], a.m[1] + b.m[1], a.m[2] + b.m[2], a.m[3] + b.m[3]}};
    }

    friend Matrix2x2 operator*(const Matrix2x2& a, const Matrix2x2& b) {
        return {{
            a.m[0] * b.m[0] + a.m[1] * b.m[2],
            a.m[0] * b.m[1] + a.m[1] * b.m[3],
            a.m[2] * b.m[0] + a.m[3] * b.m[2],
            a.m[2] * b.m[1] + a.m[3] * b.m[3],
        }};
    }

    friend std::ostream& operator<<(std::ostream& os, const Matrix2x2& x) {
        return os << '[' << x.m[0] << ' ' << x.m[1] << "; " << x.m[2] << ' ' << x.m[3] << ']';
    }
};

int main() {
    Matrix2x2<int> a{{1, 2, 3, 4}};
    Matrix2x2<int> b{{5, 6, 7, 8}};
    std::cout << "a+b = " << (a + b) << '\n';
    std::cout << "a*b = " << (a * b) << '\n';
}
```

Expected output:

```text
a+b = [6 8; 10 12]
a*b = [19 22; 43 50]
```

Instantiates `Matrix2x2<int>` and verifies element-wise addition and 2x2 matrix multiplication.

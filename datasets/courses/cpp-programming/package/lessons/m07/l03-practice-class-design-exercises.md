## Learning objectives

By the end of this practice lesson you will be able to:

- design small value-like and invariant-enforcing classes with clean constructors,
- mark mutators vs `const` observers accurately,
- spot initializer-order, missing-`const`, and most-vexing-parse bugs.

## Beginner

**B1. Rectangle class.** Create `Rectangle(double w, double h)` clamping negative values to `0`, with `area()`, `perimeter()`, and `scale(double factor)`.

**B2. Counter with step.** Create `Counter(int start = 0, int step = 1)` with `increment()`, `reset()`, and `value() const`.

## Intermediate

**I1. Rational number.** Create `Rational(int num, int den)` that refuses `den == 0` (falls back to `1`) and automatically reduces the fraction using `std::gcd` in the constructor.

**I2. Stopwatch / Lap tracker.** Create a `LapTracker` storing lap times in a `std::vector<double>`, exposing `add_lap(double)`, `best_lap() const`, and `count() const`.

## Advanced

**A1. Bounded RingBuffer.** Implement a fixed-capacity integer circular buffer (`capacity` 4) supporting `push(int)` (overwriting oldest when full) and `sum() const`.

## Debugging exercise

```cpp
class Box {
    int width_;
public:
    Box() : width_(10) {}
    int width() { return width_; } // BUG: missing const
};

void show(const Box& b) {
    std::cout << b.width() << '\n'; // Compile error!
}
```

**What is wrong?** `show` receives `const Box&`, so it can only call `const`-qualified member functions. Add `const` after `int width()`.

## Real-world scenario: shopping cart item

E-commerce backends model `CartLine` with SKU, unit price in integer cents (never floating-point currency!), and quantity >= 1, guaranteeing line subtotals never suffer binary rounding drift. Adding a `line_total_cents() const` observer lets reporting modules sum carts through `const CartLine&` without copying strings.

## Self-check challenge

Add an `is_full() const` method and a `clear()` method to `RingBuffer4`, then write three assertions testing empty state, wrap-around overwrite, and reset behavior.

#### Example: B1/I1 solutions: Rectangle and reduced Rational

```cpp
#include <iostream>
#include <numeric>

class Rectangle {
public:
    Rectangle(double w, double h) : w_(w > 0 ? w : 0), h_(h > 0 ? h : 0) {}
    double area() const { return w_ * h_; }
    double perimeter() const { return 2.0 * (w_ + h_); }
    void scale(double f) {
        if (f > 0) { w_ *= f; h_ *= f; }
    }
private:
    double w_, h_;
};

class Rational {
public:
    Rational(int num, int den) {
        if (den == 0) den = 1;
        if (den < 0) { num = -num; den = -den; }
        int g = std::gcd(num < 0 ? -num : num, den);
        num_ = num / g;
        den_ = den / g;
    }
    void print() const { std::cout << num_ << '/' << den_; }
private:
    int num_, den_;
};

int main() {
    Rectangle r(3.0, 4.0);
    r.scale(2.0);
    std::cout << "area=" << r.area() << " perim=" << r.perimeter() << '\n';

    Rational q(18, -24);
    q.print();
    std::cout << '\n';
}
```

Expected output:

```text
area=48 perim=28
-3/4
```

`std::gcd` (from `<numeric>`) normalizes `18 / -24` to `-3/4` at construction time so the invariant always holds.

#### Example: A1 solution: fixed-capacity RingBuffer

```cpp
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
```

Expected output:

```text
size=4 sum=140
```

After pushing 5 values into capacity 4, `50` overwrites `10`, leaving `{50, 20, 30, 40}` whose sum is `140`.

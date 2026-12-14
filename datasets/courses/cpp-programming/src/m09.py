from h import L, C, Q, A, M
from links import links

op_overload = L("Operator Overloading and C++20 Comparisons", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- overload arithmetic (`+`), stream insertion (`<<`), subscript (`[]`), and comparison operators cleanly,
- decide when an operator should be a member function vs a non-member (`friend`) function,
- use C++20 defaulted comparisons (`<=>` and `==`) to generate all six relational operators concisely,
- follow the rule of least surprise so overloaded operators match mathematical intuition.

## Designing natural operators

Operator overloading lets user-defined value types (`Vec2`, `Money`, `Matrix`) behave like built-in numbers. Keep two design rules in mind:
1. Only overload an operator when its meaning is obvious (`a + b` for vectors or durations; never use `+` to mean "disconnect from server").
2. Implement symmetric binary operators (`+`, `==`, `<=>`) as non-member functions (often `friend`s) so implicit conversions apply equally to left and right operands, and implement mutating compound operators (`+=`, `[]`) as members.

## C++20 three-way comparison (`<=>`)

Before C++20, supporting `<`, `<=`, `>`, `>=`, `==`, `!=` required six functions. With `#include <compare>`, writing `auto operator<=>(const Version&) const = default;` automatically generates all four ordering operators plus `==` and `!=` comparing members in declaration order!

## Real-world application and common mistakes

Date/time libraries (`std::chrono::duration`), complex numbers (`std::complex`), and linear algebra types (`glm::vec3`, `Eigen::Matrix`) rely on intuitive arithmetic and comparison operators so formulas read cleanly like textbook math.

- Forgetting to return `std::ostream&` from `operator<<`, which breaks chained printing (`std::cout << a << b`).
- Returning a local object by reference (`const Vec2& operator+(...)`) — always return new computed values by **value**.
- Implementing `operator+` separately from `operator+=` instead of writing `operator+` in terms of `operator+=`, which duplicates arithmetic logic and risks inconsistencies.
- Overloading operators with surprising semantics (such as `operator+` mutating its left operand in place).
""", code=[
    C("Vec2 operators and C++20 defaulted <=>", r"""
#include <compare>
#include <iostream>

struct Vec2 {
    double x = 0.0;
    double y = 0.0;

    Vec2& operator+=(const Vec2& rhs) {
        x += rhs.x;
        y += rhs.y;
        return *this;
    }

    friend Vec2 operator+(Vec2 lhs, const Vec2& rhs) {
        lhs += rhs;
        return lhs;
    }

    friend std::ostream& operator<<(std::ostream& os, const Vec2& v) {
        return os << '(' << v.x << ", " << v.y << ')';
    }
};

struct SemVer {
    int major;
    int minor;
    int patch;
    auto operator<=>(const SemVer&) const = default;
};

int main() {
    Vec2 a{1.5, 2.0}, b{2.5, -0.5};
    Vec2 c = a + b;
    std::cout << a << " + " << b << " = " << c << '\n';

    SemVer v1{2, 1, 0}, v2{2, 4, 1};
    std::cout << std::boolalpha << "v1 < v2: " << (v1 < v2)
              << ", v1 == v2: " << (v1 == v2) << '\n';
}
""", r"""
(1.5, 2) + (2.5, -0.5) = (4, 1.5)
v1 < v2: true, v1 == v2: false
""", "`operator+` reuses `operator+=` so arithmetic logic lives in one place. `SemVer` gets all six comparison operators from one `= default` spaceship operator."),
], links=links("operators", "comparison"))

templates = L("Function Templates, Class Templates and C++20 Concepts", 50, r"""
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
""", code=[
    C("Generic FixedStack<T, N> and C++20 concept-constrained sum", r"""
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
""", r"""
int sum: 20
double sum: 7
popped: second, remaining: 1
""", "`Numeric` combines standard concepts `std::integral` and `std::floating_point`. `FixedStack<std::string, 3>` uses both a type parameter `T` and a compile-time size parameter `Cap`."),
], links=links("templates", "ftemplate", "ctemplate", "concepts", "v:templates"))

practice = L("Practice: Operators and Generic Templates", 55, r"""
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
""", code=[
    C("I1/B1 solutions: Duration operators and constrained min_of", r"""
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
""", r"""
4 apple
1:35 + 2:20 = 3:55 (d1 < d2: true)
""", "`std::totally_ordered` ensures `T` supports comparisons. Note saving/restoring stream fill flags isn't needed here since `setfill('0')` only formats the 2-digit seconds."),
    C("A1 solution: Matrix2x2<T> template", r"""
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
""", r"""
a+b = [6 8; 10 12]
a*b = [19 22; 43 50]
""", "Instantiates `Matrix2x2<int>` and verifies element-wise addition and 2x2 matrix multiplication."),
])

quiz = L("Quiz: Operator Overloading and Templates", 20, r"""
## Learning objectives

- Verify your understanding of operator overloading rules, C++20 `<=>`, templates, and concepts.
""", quiz=[
    Q("mcq", "What return type should `operator<<` for stream output have?", 2,
      "Returning `std::ostream&` lets callers chain `std::cout << a << b << '\\n';`.",
      options=["void", "std::ostream by value", "std::ostream&", "bool"]),
    Q("mcq", "Where should template definitions normally be placed in multi-file C++ projects?", 1,
      "The compiler needs the full template definition at each instantiation site, so templates usually live in header files.",
      options=["Only in main.cpp", "In header (.hpp) files", "Only in compiled .o files", "Inside static libraries only"]),
    Q("truefalse", "Writing `auto operator<=>(const Point&) const = default;` automatically provides `==`, `!=`, `<`, `<=`, `>`, and `>=` in C++20.", True,
      "Defaulting `<=>` instructs the compiler to synthesize `==` as well as all four ordering operators."),
    Q("fill", "Which C++20 header provides standard concepts such as `std::integral` and `std::totally_ordered`?", "<concepts>",
      "Standard library concepts live in `<concepts>`."),
    Q("short", "Why does calling `max_val(3, 4.5)` on `template <typename T> T max_val(T a, T b)` fail to compile?",
      "Template type deduction finds conflicting types (`int` for `a` and `double` for `b`) and does not perform implicit conversions to unify `T`.",
      "Specify `max_val<double>(3, 4.5)` explicitly or use two template parameters."),
    Q("mcq", "Which operator is best implemented as a member function that modifies `*this` and returns `*this` by reference?", 1,
      "Compound assignment (`+=`, `-=`) mutates the left operand and returns `T&` (`*this`); binary `+` can then be written as a non-member reusing `+=`.",
      options=["operator<<", "operator+=", "operator+", "operator=="]),
    Q("truefalse", "Templates incur runtime virtual-table dispatch overhead on every call just like `virtual` member functions.", False,
      "Templates are instantiated at compile time for each concrete type, giving static dispatch with zero virtual-call overhead."),
])

assignment = L("Assignment: Generic RingQueue<T, N> with Operators", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- build a reusable class template parameterized by both element type `T` and compile-time capacity `N`,
- overload `operator[]`, `operator==`, and `operator<<` for ergonomic inspection and testing,
- enforce safe bounds and full/empty preconditions without leaking memory.

## Design and edge-case notes

Unlike the `RingBuffer` in Module 6 that overwrote older elements, a bounded `RingQueue<T, N>` behaves as a FIFO queue: `enqueue` returns `false` when full (`count == N`), and `dequeue` throws `std::underflow_error` when empty. Two queues are equal (`==`) if they have the same `size()` and matching elements in logical FIFO order, even if their internal `head_` indices differ because of wrap-around!
""", assignment=A(
    "Generic RingQueue<T, N> with Operators",
    r"""
Implement `template <typename T, std::size_t N> class RingQueue` supporting `enqueue`, `dequeue`, `size`, `empty`, `full`, `operator[]` (logical index 0 = oldest item), `operator==`, and `operator<<`, and test wrap-around equality with `int` and `std::string`.
""",
    [
        "Use `std::array<T, N>` internally with `head_`, `tail_`, and `count_` indices.",
        "`enqueue(const T&)` returns `false` when `full()`, else stores at `tail_` and wraps modulo `N`.",
        "`dequeue()` throws `std::underflow_error` when `empty()`, else returns oldest item and advances `head_`.",
        "`operator[](std::size_t i) const` accesses `(head_ + i) % N` (throw `std::out_of_range` if `i >= count_`).",
        "Overload `operator==` and `operator<<` using logical FIFO order so wrapped queues compare equal properly.",
    ],
    [("Template design and wrap-around indexing", 30), ("Bounds and empty/full safety", 20),
     ("Logical-order operator[] and operator==", 25), ("Stream operator<<", 15),
     ("Clean tests with two element types", 10)],
    ["Because `RingQueue` is a template, test wrap-around equality by pushing 4 items, popping 2, pushing 2 more, and comparing with a fresh queue containing the same logical sequence."],
    C("RingQueue template reference solution", r"""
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
""", r"""
full push 5: false
dequeued: 1, 2
q1 = [3, 4, 5, 6], q2 = [3, 4, 5, 6], equal? true
jobs = [build, test], top = build
""", "Verifies FIFO wrap-around, capacity rejection, logical indexing, and equality across differently aligned internal buffers."),
))

MODULE = M("Operator Overloading and Templates",
           "Operator overloading rules, C++20 spaceship <=>, function and class templates, and C++20 concepts.",
           [op_overload, templates], [practice], [quiz, assignment])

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

#### Example: Vec2 operators and C++20 defaulted <=>

```cpp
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
```

Expected output:

```text
(1.5, 2) + (2.5, -0.5) = (4, 1.5)
v1 < v2: true, v1 == v2: false
```

`operator+` reuses `operator+=` so arithmetic logic lives in one place. `SemVer` gets all six comparison operators from one `= default` spaceship operator.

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

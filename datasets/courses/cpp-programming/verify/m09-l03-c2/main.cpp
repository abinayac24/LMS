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

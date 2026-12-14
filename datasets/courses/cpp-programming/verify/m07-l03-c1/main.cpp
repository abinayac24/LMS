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

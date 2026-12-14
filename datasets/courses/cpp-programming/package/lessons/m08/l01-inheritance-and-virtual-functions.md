## Learning objectives

By the end of this lesson you will be able to:

- model an "is-a" hierarchy using `public` inheritance and base-class constructor forwarding,
- explain static vs dynamic dispatch and why `virtual` enables runtime polymorphism,
- use `override` and `final` so the compiler catches signature mismatches,
- explain why polymorphic base classes **must** define a `virtual` destructor.

## Public inheritance ("is-a")

When `class Circle : public Shape`, every `Circle` is a `Shape` and inherits `Shape`'s public and `protected` interface. The derived constructor invokes the base constructor in its member initializer list: `Circle(double r) : Shape("Circle"), radius_(r) {}`.

## Runtime polymorphism with virtual and override

Without `virtual`, calling `s->area()` through a `Shape*` or `const Shape&` always calls `Shape::area()` (static binding). Marking `virtual double area() const` in the base class enables **dynamic dispatch** via the object's vtable, so calling through a `Shape&` runs `Circle::area()` or `Rectangle::area()` based on the actual runtime object.

Always put `override` on overridden methods in derived classes: if you accidentally forget `const` or mistype a parameter type, the compiler fails immediately instead of silently creating a separate non-overriding method.

## The virtual destructor rule

If a caller deletes a `Derived` object through a `Base*` pointer (`delete base_ptr;`) and `~Base()` is NOT `virtual`, only `~Base()` runs and `Derived`'s members leak — undefined behaviour! Rule: **any class with at least one `virtual` function must have a `public: virtual ~Base() = default;` (or a `protected` non-virtual destructor if deletion through base pointers is forbidden).**

## Real-world application and common mistakes

GUI frameworks, game entity systems, and document renderers store heterogeneous objects (`Button`, `Label`, `Slider`) in containers of `std::unique_ptr<Widget>` and invoke `draw()` polymorphically each frame. Remember two common mistakes: omitting `override` allows subtle signature drift (like dropping `const`) to silently disable polymorphism, and calling a `virtual` method inside a base constructor or destructor only dispatches to the base version because the derived part is not yet constructed or has already been destroyed.

#### Example: Polymorphic Shape hierarchy with virtual and override

```cpp
#include <iostream>
#include <memory>
#include <string>
#include <vector>

class Shape {
public:
    explicit Shape(std::string name) : name_(std::move(name)) {}
    virtual ~Shape() = default;

    virtual double area() const = 0;
    const std::string& name() const { return name_; }

private:
    std::string name_;
};

class Rect final : public Shape {
public:
    Rect(double w, double h) : Shape("Rect"), w_(w), h_(h) {}
    double area() const override { return w_ * h_; }
private:
    double w_, h_;
};

class Circle final : public Shape {
public:
    explicit Circle(double r) : Shape("Circle"), r_(r) {}
    double area() const override { return 3.141592653589793 * r_ * r_; }
private:
    double r_;
};

int main() {
    std::vector<std::unique_ptr<Shape>> shapes;
    shapes.push_back(std::make_unique<Rect>(3.0, 4.0));
    shapes.push_back(std::make_unique<Circle>(2.0));

    double total = 0.0;
    for (const auto& s : shapes) {
        std::cout << s->name() << " area = " << s->area() << '\n';
        total += s->area();
    }
    std::cout << "Total area = " << total << '\n';
}
```

Expected output:

```text
Rect area = 12
Circle area = 12.5664
Total area = 24.5664
```

`Shape` is an abstract base class (`= 0` pure virtual `area()`). `std::unique_ptr<Shape>` owns polymorphic `Rect` and `Circle` objects safely and destroys them via `virtual ~Shape()`.

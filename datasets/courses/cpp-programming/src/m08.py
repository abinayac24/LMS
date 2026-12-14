from h import L, C, Q, A, M
from links import links

inheritance = L("Inheritance and Virtual Functions", 50, r"""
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
""", code=[
    C("Polymorphic Shape hierarchy with virtual and override", r"""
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
""", r"""
Rect area = 12
Circle area = 12.5664
Total area = 24.5664
""", "`Shape` is an abstract base class (`= 0` pure virtual `area()`). `std::unique_ptr<Shape>` owns polymorphic `Rect` and `Circle` objects safely and destroys them via `virtual ~Shape()`."),
], links=links("derived", "virtual"))

interfaces = L("Abstract Interfaces, Object Slicing and Composition", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- define pure abstract interfaces (`= 0` methods and virtual destructor, no mutable data),
- diagnose **object slicing** when derived objects are passed or stored by value,
- explain why "prefer composition over inheritance" produces cleaner architectures,
- use `dynamic_cast` safely only when downcasting is genuinely unavoidable.

## Abstract interfaces in C++

C++ has no separate `interface` keyword; instead, an interface is a class with a `virtual ~Interface() = default;` and pure virtual functions (`virtual void send(std::string_view msg) = 0;`). Any class containing at least one pure virtual function is **abstract** and cannot be instantiated directly.

## Beware of object slicing!

If a function takes `Shape s` **by value** instead of `const Shape& s`, passing a `Circle` copies only the `Shape` base part and **slices off** `Circle`'s `radius_` and vtable pointer. Always pass and store polymorphic types by reference (`const Base&`) or pointer (`std::unique_ptr<Base>`).

## Real-world application: composition over inheritance

Plugin architectures (loggers, payment gateways, storage backends) use abstract interfaces to decouple callers from implementations. Meanwhile, when a `Car` "has-an" `Engine`, hold `Engine` as a member field (composition) instead of inheriting `Car : public Engine`. Inheritance models tight coupling ("is-a" substitution), whereas composition keeps interfaces minimal, swap-friendly, and independently testable.

## When dynamic_cast makes sense (and when it does not)

If you find yourself writing chains of `if (auto* e = dynamic_cast<EmailNotifier*>(p))` inside callers, your base interface is missing a virtual operation. Reserve `dynamic_cast` for rare boundary inspections where an optional capability interface is queried safely via `dynamic_cast<Auditable*>(ptr)`. Always prefer adding cohesive virtual methods to the base abstraction so client code remains decoupled from concrete subclasses.
""", code=[
    C("Notifier interface and composition in AlertService", r"""
#include <iostream>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

class Notifier {
public:
    virtual ~Notifier() = default;
    virtual void send(std::string_view msg) const = 0;
};

class EmailNotifier : public Notifier {
public:
    explicit EmailNotifier(std::string addr) : addr_(std::move(addr)) {}
    void send(std::string_view msg) const override {
        std::cout << "[EMAIL -> " << addr_ << "] " << msg << '\n';
    }
private:
    std::string addr_;
};

class SlackNotifier : public Notifier {
public:
    explicit SlackNotifier(std::string channel) : channel_(std::move(channel)) {}
    void send(std::string_view msg) const override {
        std::cout << "[SLACK #" << channel_ << "] " << msg << '\n';
    }
private:
    std::string channel_;
};

class AlertService {
public:
    void add_channel(std::unique_ptr<Notifier> n) {
        channels_.push_back(std::move(n));
    }
    void broadcast(std::string_view msg) const {
        for (const auto& ch : channels_) ch->send(msg);
    }
private:
    std::vector<std::unique_ptr<Notifier>> channels_; // composition
};

int main() {
    AlertService alerts;
    alerts.add_channel(std::make_unique<EmailNotifier>("ops@example.com"));
    alerts.add_channel(std::make_unique<SlackNotifier>("incidents"));
    alerts.broadcast("Disk usage exceeded 90%");
}
""", r"""
[EMAIL -> ops@example.com] Disk usage exceeded 90%
[SLACK #incidents] Disk usage exceeded 90%
""", "`AlertService` composes a vector of `Notifier` interfaces and broadcasts to any channel implementation without knowing concrete types."),
], links=links("abstract", "virtual"))

practice = L("Practice: Inheritance and Polymorphism", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- design clean abstract base classes and concrete overrides with `override`,
- store heterogeneous derived objects in `std::vector<std::unique_ptr<Base>>`,
- identify object slicing and missing virtual destructors in faulty hierarchies.

## Beginner

**B1. Greeting hierarchy.** Define base class `Greeter` with `virtual std::string greet(std::string_view name) const = 0;`, and concrete classes `FormalGreeter` and `CasualGreeter`.

## Intermediate

**I1. Employee payroll.** Create abstract `Employee` (`name()`, `virtual double monthly_pay() const = 0`) with `SalariedEmployee` (fixed salary) and `HourlyEmployee` (rate x hours). Sum the payroll for a mixed team.

**I2. Discount strategy.** Create interface `Discount` (`apply(double total) const`) with `NoDiscount`, `FlatDiscount(double amount)`, and `PercentDiscount(double pct)` (never returning < 0).

## Advanced

**A1. Expression tree evaluation.** Model an arithmetic AST with `Expr` (`eval() const`), `Literal(double)`, `Add(left, right)`, and `Mul(left, right)` using `std::unique_ptr<Expr>` children, and evaluate `(2 + 3) * 4`.

## Debugging exercise

```cpp
struct Base {
    virtual void run() const { std::cout << "Base\n"; }
};
struct Sub : Base {
    void run() { std::cout << "Sub\n"; } // BUG: missing const!
};
```

**What is wrong?** Because `Sub::run` lacks `const`, it **hides** `Base::run() const` instead of overriding it. Calling `run()` through `const Base&` invokes `Base::run()`. Writing `void run() const override` turns this silent bug into an immediate compile error.

## Real-world scenario: payment gateway adapter

Checkout pipelines talk to a `PaymentProcessor` interface (`charge(long cents)`) backed by Stripe, UPI, or a deterministic in-memory `MockProcessor` during automated unit tests. Swapping implementations requires zero changes to the checkout business logic.

## Self-check extension

Add a `Sub(left, right)` node to the arithmetic expression tree and verify `(10 - 3) * (2 + 4)` evaluates to `42`.
""", code=[
    C("I1 solution: polymorphic Employee payroll", r"""
#include <iomanip>
#include <iostream>
#include <memory>
#include <string>
#include <vector>

class Employee {
public:
    explicit Employee(std::string name) : name_(std::move(name)) {}
    virtual ~Employee() = default;
    const std::string& name() const { return name_; }
    virtual double monthly_pay() const = 0;
private:
    std::string name_;
};

class SalariedEmployee final : public Employee {
public:
    SalariedEmployee(std::string n, double salary) : Employee(std::move(n)), salary_(salary) {}
    double monthly_pay() const override { return salary_; }
private:
    double salary_;
};

class HourlyEmployee final : public Employee {
public:
    HourlyEmployee(std::string n, double rate, double hours)
        : Employee(std::move(n)), rate_(rate), hours_(hours) {}
    double monthly_pay() const override { return rate_ * hours_; }
private:
    double rate_, hours_;
};

int main() {
    std::vector<std::unique_ptr<Employee>> staff;
    staff.push_back(std::make_unique<SalariedEmployee>("Ananya", 6500.0));
    staff.push_back(std::make_unique<HourlyEmployee>("Kiran", 45.0, 120.0));

    std::cout << std::fixed << std::setprecision(2);
    double total = 0.0;
    for (const auto& e : staff) {
        double pay = e->monthly_pay();
        total += pay;
        std::cout << e->name() << ": " << pay << '\n';
    }
    std::cout << "Total payroll: " << total << '\n';
}
""", r"""
Ananya: 6500.00
Kiran: 5400.00
Total payroll: 11900.00
""", "Virtual dispatch invokes each subclass's `monthly_pay()` cleanly through `std::unique_ptr<Employee>`."),
    C("A1 solution: polymorphic arithmetic expression tree", r"""
#include <iostream>
#include <memory>

class Expr {
public:
    virtual ~Expr() = default;
    virtual double eval() const = 0;
};

class Literal final : public Expr {
public:
    explicit Literal(double v) : v_(v) {}
    double eval() const override { return v_; }
private:
    double v_;
};

class BinaryExpr : public Expr {
protected:
    std::unique_ptr<Expr> lhs_, rhs_;
public:
    BinaryExpr(std::unique_ptr<Expr> l, std::unique_ptr<Expr> r)
        : lhs_(std::move(l)), rhs_(std::move(r)) {}
};

class Add final : public BinaryExpr {
public:
    using BinaryExpr::BinaryExpr;
    double eval() const override { return lhs_->eval() + rhs_->eval(); }
};

class Mul final : public BinaryExpr {
public:
    using BinaryExpr::BinaryExpr;
    double eval() const override { return lhs_->eval() * rhs_->eval(); }
};

int main() {
    auto tree = std::make_unique<Mul>(
        std::make_unique<Add>(std::make_unique<Literal>(2), std::make_unique<Literal>(3)),
        std::make_unique<Literal>(4));
    std::cout << "(2 + 3) * 4 = " << tree->eval() << '\n';
}
""", r"""
(2 + 3) * 4 = 20
""", "Recursive polymorphic `eval()` computes `(2 + 3) * 4 = 20`, and `virtual ~Expr()` cleans up the entire tree automatically."),
])

quiz = L("Quiz: Inheritance and Polymorphism", 20, r"""
## Learning objectives

- Check your understanding of `virtual`, `override`, `final`, pure virtual interfaces, object slicing, and virtual destructors.
""", quiz=[
    Q("mcq", "Why should a polymorphic base class declare `virtual ~Base() = default;`?", 2,
      "Deleting a derived object through a `Base*` without a virtual destructor triggers undefined behaviour and skips the derived destructor.",
      options=["To allow multiple inheritance", "To make the class abstract", "To ensure the derived destructor runs when deleted via Base*", "To prevent copying"]),
    Q("mcq", "What happens when you pass a `Derived` object by value to `void f(Base b)`?", 0,
      "Passing by value copies only the `Base` subobject and discards `Derived` fields and behaviour (object slicing).",
      options=["Object slicing discards the Derived part", "Dynamic dispatch still calls Derived methods", "Compilation always fails", "Derived is moved onto the heap"]),
    Q("truefalse", "A class with at least one pure virtual function (`= 0`) can still have constructors and non-virtual helper methods.", True,
      "Abstract base classes often initialize shared base state in constructors and provide non-virtual helpers, even though they cannot be instantiated directly."),
    Q("fill", "Which C++11 specifier tells the compiler to verify that a derived method actually matches a base virtual signature?", "override",
      "`override` makes signature mismatches (like missing `const`) a compile-time error."),
    Q("short", "When is composition (`has-a`) preferred over public inheritance (`is-a`)?",
      "Whenever one class simply uses another class's capabilities internally rather than needing substitutable polymorphic behaviour.",
      "Composition avoids tight coupling and keeps public interfaces smaller."),
    Q("mcq", "Which keyword prevents any further class from inheriting from a class or overriding a virtual method?", 2,
      "`final` on a class forbids subclassing, and `final` on a virtual method forbids further overrides in subclasses (and lets the compiler devirtualize direct calls).",
      options=["const", "static", "final", "explicit"]),
])

assignment = L("Assignment: Plugin Text Formatter Pipeline", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- design an abstract `TextFilter` interface with multiple interchangeable concrete implementations,
- compose a `Pipeline` class that owns filters via `std::unique_ptr<TextFilter>`,
- apply polymorphism to process multi-line text inputs without `switch` or type tags.

## Design and edge-case notes

Avoid adding a `type` enum or `dynamic_cast` inside `Pipeline` — let virtual dispatch do the work. Handle empty strings safely in every filter (`TrimFilter`, `CollapseSpacesFilter`, `PrefixFilter`, and `UpperFilter`), and test chaining them in sequence on sample input lines.
""", assignment=A(
    "Plugin Text Formatter Pipeline",
    r"""
Build a `TextFilter` interface (`virtual std::string apply(std::string_view) const = 0;`) with four concrete filters (`TrimFilter`, `UpperFilter`, `PrefixFilter`, `ReplaceCharFilter`) and a `Pipeline` class that runs a sequence of filters on input strings.
""",
    [
        "Define abstract `TextFilter` with `virtual ~TextFilter() = default;` and pure virtual `apply`.",
        "Implement `TrimFilter` (strips leading/trailing whitespace), `UpperFilter`, `PrefixFilter(prefix)`, and `ReplaceCharFilter(from, to)`.",
        "Implement `Pipeline` storing `std::vector<std::unique_ptr<TextFilter>>` with `add(std::unique_ptr<TextFilter>)` and `run(std::string) const`.",
        "Use `override` on every overridden method and `final` on concrete filter classes.",
        "Run the pipeline on three sample inputs including an empty/whitespace-only string.",
    ],
    [("Abstract interface and virtual destructor", 20), ("Four correct concrete filters", 35),
     ("Pipeline ownership and composition", 25), ("Edge-case handling (empty strings)", 10),
     ("Zero compiler warnings", 10)],
    ["In `TrimFilter`, find the first and last non-whitespace characters using `std::isspace(static_cast<unsigned char>(ch))`.",
     "If all characters are whitespace, return an empty `std::string` immediately."],
    C("Text filter pipeline reference solution", r"""
#include <cctype>
#include <iostream>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

class TextFilter {
public:
    virtual ~TextFilter() = default;
    virtual std::string apply(std::string_view input) const = 0;
};

class TrimFilter final : public TextFilter {
public:
    std::string apply(std::string_view input) const override {
        std::size_t first = 0;
        while (first < input.size() && std::isspace(static_cast<unsigned char>(input[first]))) ++first;
        std::size_t last = input.size();
        while (last > first && std::isspace(static_cast<unsigned char>(input[last - 1]))) --last;
        return std::string(input.substr(first, last - first));
    }
};

class ReplaceCharFilter final : public TextFilter {
public:
    ReplaceCharFilter(char from, char to) : from_(from), to_(to) {}
    std::string apply(std::string_view input) const override {
        std::string out(input);
        for (char& ch : out) {
            if (ch == from_) ch = to_;
        }
        return out;
    }
private:
    char from_, to_;
};

class UpperFilter final : public TextFilter {
public:
    std::string apply(std::string_view input) const override {
        std::string out(input);
        for (char& ch : out) {
            ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
        }
        return out;
    }
};

class PrefixFilter final : public TextFilter {
public:
    explicit PrefixFilter(std::string prefix) : prefix_(std::move(prefix)) {}
    std::string apply(std::string_view input) const override {
        return input.empty() ? std::string{} : prefix_ + std::string(input);
    }
private:
    std::string prefix_;
};

class Pipeline {
public:
    void add(std::unique_ptr<TextFilter> filter) {
        filters_.push_back(std::move(filter));
    }
    std::string run(std::string text) const {
        for (const auto& f : filters_) {
            text = f->apply(text);
        }
        return text;
    }
private:
    std::vector<std::unique_ptr<TextFilter>> filters_;
};

int main() {
    Pipeline p;
    p.add(std::make_unique<TrimFilter>());
    p.add(std::make_unique<ReplaceCharFilter>(' ', '_'));
    p.add(std::make_unique<UpperFilter>());
    p.add(std::make_unique<PrefixFilter>("TAG:"));

    for (const char* sample : {"  hello world  ", "   ", " cpp 20 rocks "}) {
        std::cout << '[' << p.run(sample) << "]\n";
    }
}
""", r"""
[TAG:HELLO_WORLD]
[]
[TAG:CPP_20_ROCKS]
""", "Chains four polymorphic filters without conditional branches; an all-whitespace input trims to empty and stays empty."),
))

MODULE = M("Inheritance, Polymorphism and Abstract Interfaces",
           "Public inheritance, virtual dispatch, override and final, virtual destructors, pure virtual interfaces, slicing and composition.",
           [inheritance, interfaces], [practice], [quiz, assignment])

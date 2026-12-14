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

#### Example: I1 solution: polymorphic Employee payroll

```cpp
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
```

Expected output:

```text
Ananya: 6500.00
Kiran: 5400.00
Total payroll: 11900.00
```

Virtual dispatch invokes each subclass's `monthly_pay()` cleanly through `std::unique_ptr<Employee>`.

#### Example: A1 solution: polymorphic arithmetic expression tree

```cpp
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
```

Expected output:

```text
(2 + 3) * 4 = 20
```

Recursive polymorphic `eval()` computes `(2 + 3) * 4 = 20`, and `virtual ~Expr()` cleans up the entire tree automatically.

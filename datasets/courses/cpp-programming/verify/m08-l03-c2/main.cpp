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

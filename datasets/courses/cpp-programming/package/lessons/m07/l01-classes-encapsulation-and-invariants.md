## Learning objectives

By the end of this lesson you will be able to:

- define a `class` or `struct` combining data members and member functions,
- enforce invariants using `private` fields and validated `public` methods,
- write `const`-qualified getter/observer member functions,
- distinguish `struct` (public by default) from `class` (private by default).

## From passive structs to encapsulated classes

In C++, `struct` and `class` are almost identical: both can have data members, member functions, constructors, and destructors. The only language difference is default access: `struct` defaults to `public`, while `class` defaults to `private`. By convention, use `struct` for plain passive data bundles (like `Point { double x; double y; };`) and `class` when the type protects an **invariant** — a rule that must always stay true (for example, a `BankAccount` balance never turns silently negative, or a `Date` always has a valid month `1..12`).

## Member functions and const correctness

Inside a member function, `this` is a pointer to the current object. Marking an observer method `const` (`double balance() const { return balance_; }`) promises not to modify the object, which allows callers holding a `const BankAccount&` to invoke that method.

## Real-world application and common mistakes

Domain models in banking, inventory, and healthcare systems wrap primitive numbers inside dedicated classes (`Money`, `Quantity`, `Temperature`) so business rules cannot be bypassed by callers anywhere in the codebase.

- Making every field `private` and blindly adding trivial public `get_x()`/`set_x()` without validation — that breaks encapsulation without adding safety. Expose meaningful domain operations (`deposit`, `withdraw`) instead.
- Forgetting `const` on read-only methods, making your class unusable through `const&` parameters.
- Forgetting the trailing semicolon `;` after the closing brace of a class definition.
- Mutating internal state inside a method whose name sounds read-only — keep observers strictly `const` and side-effect free.

#### Example: Encapsulated BankAccount with invariants

```cpp
#include <iomanip>
#include <iostream>
#include <string>

class BankAccount {
public:
    BankAccount(std::string owner, double initial_balance)
        : owner_(std::move(owner)),
          balance_(initial_balance >= 0.0 ? initial_balance : 0.0) {}

    bool deposit(double amount) {
        if (amount <= 0.0) return false;
        balance_ += amount;
        return true;
    }

    bool withdraw(double amount) {
        if (amount <= 0.0 || amount > balance_) return false;
        balance_ -= amount;
        return true;
    }

    const std::string& owner() const { return owner_; }
    double balance() const { return balance_; }

private:
    std::string owner_;
    double balance_;
};

void print_summary(const BankAccount& acc) {
    std::cout << std::fixed << std::setprecision(2)
              << acc.owner() << ": " << acc.balance() << '\n';
}

int main() {
    BankAccount acct("Meera", 500.0);
    acct.deposit(250.0);
    std::cout << "withdraw 900 ok? " << std::boolalpha << acct.withdraw(900.0) << '\n';
    std::cout << "withdraw 120 ok? " << acct.withdraw(120.0) << '\n';
    print_summary(acct);
}
```

Expected output:

```text
withdraw 900 ok? false
withdraw 120 ok? true
Meera: 630.00
```

Because `owner_` and `balance_` are `private`, external code cannot put `acct` into a negative balance. `print_summary` takes `const BankAccount&` and calls `const` member functions.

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

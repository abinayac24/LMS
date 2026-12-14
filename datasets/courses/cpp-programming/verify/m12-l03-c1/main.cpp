#include <iostream>
#include <stdexcept>
#include <string>

struct AppError : std::runtime_error { using std::runtime_error::runtime_error; };
struct ConfigError : AppError { using AppError::AppError; };

class LedgerAccount {
public:
    LedgerAccount(std::string id, long balance, bool fail_deposit = false)
        : id_(std::move(id)), balance_(balance), fail_deposit_(fail_deposit) {}

    void withdraw(long cents) {
        if (cents <= 0 || cents > balance_) throw std::runtime_error("insufficient funds");
        balance_ -= cents;
    }
    void deposit(long cents) {
        if (fail_deposit_) throw std::runtime_error("account frozen");
        balance_ += cents;
    }
    long balance() const noexcept { return balance_; }
private:
    std::string id_;
    long balance_;
    bool fail_deposit_;
};

void transfer(LedgerAccount& from, LedgerAccount& to, long cents) {
    from.withdraw(cents);
    try {
        to.deposit(cents);
    } catch (...) {
        from.deposit(cents); // rollback
        throw;
    }
}

int main() {
    LedgerAccount a("A", 1000), b("B", 500, true);
    try {
        transfer(a, b, 300);
    } catch (const ConfigError& e) {
        std::cout << "Config: " << e.what() << '\n';
    } catch (const std::exception& e) {
        std::cout << "Transfer failed: " << e.what() << '\n';
    }
    std::cout << "Balances after rollback: A=" << a.balance() << " B=" << b.balance() << '\n';
}

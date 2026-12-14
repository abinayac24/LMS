## Learning objectives

By the end of this practice lesson you will be able to:

- design exception-safe functions using copy-and-swap and RAII,
- choose appropriately between `static_assert`, `assert`, and exceptions,
- diagnose silent bugs caused by catching by value or placing side effects inside `assert`.

## Beginner

**B1. Safe integer division.** Write `int safe_div(int a, int b)` throwing `std::invalid_argument` if `b == 0` and test both valid and error paths.

## Intermediate

**I1. Config port/timeout parser.** Parse `"port=8080;timeout=30"` into a struct, throwing `std::runtime_error` on missing `=` or non-positive numbers.

**I2. Exception hierarchy.** Define `AppError : std::runtime_error` with subclasses `ConfigError` and `NetworkError`, and verify catch-order (derived before base).

## Advanced

**A1. Transactional balance transfer.** Write `transfer(Account& from, Account& to, long cents)` providing the strong exception guarantee even if `to.deposit` throws after `from.withdraw` succeeds.

## Debugging exercise

```cpp
bool init_system() { /* ... */ return true; }

int main() {
    assert(init_system()); // BUG in release builds!
}
```

**What is wrong?** When compiled with `-DNDEBUG` (standard Release mode), `assert(...)` expands to `((void)0)`, so `init_system()` is never called at all! Always store the result in a variable first: `bool ok = init_system(); assert(ok);` (or handle the failure explicitly in production).

## Real-world scenario: payment ledger atomicity

Financial services pair copy-and-swap / rollback guards with custom exception hierarchies so a failure mid-transaction never leaves money deducted from one account without crediting the other. Adding `noexcept` to rollback helpers guarantees recovery itself cannot fail partway through.

## Self-check extension

Add a `LedgerAccount` case where `withdraw` throws `"insufficient funds"` and verify that `transfer` propagates the error without modifying `b`'s balance. Verify also that negative or zero transfer amounts throw cleanly before mutating either account.

#### Example: I2/A1 solutions: exception order and transactional rollback

```cpp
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
```

Expected output:

```text
Transfer failed: account frozen
Balances after rollback: A=1000 B=500
```

When `b.deposit(300)` throws `"account frozen"`, `transfer` rolls back `a.deposit(300)` and rethrows (`throw;`), leaving both balances intact.

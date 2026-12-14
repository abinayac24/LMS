## Learning objectives

By the end of this assignment you will be able to:

- model two cooperating classes (`Book` and `LibraryCatalog`) with private state and invariants,
- use `inline static` ID generation and `const` observer methods,
- implement checkout, return, and availability reporting without leaking internal mutable references.

## Design and edge-case notes

Keep `Book`'s title, ISBN, and availability encapsulated. `checkout()` should fail (`return false`) if the book is already checked out, and `return_book()` should fail if the book was not checked out. `LibraryCatalog` stores a `std::vector<Book>`, assigns unique sequential IDs via an `inline static` counter, and searches by ISBN cleanly.

## Assignment: Library Book & Loan Tracker

Implement `Book` (ID, ISBN, title, available flag) and `LibraryCatalog` (add book, checkout by ISBN, return by ISBN, print inventory summary) and drive a multi-step checkout/return scenario in `main`.

### Requirements

1. `Book` uses an `inline static int next_id_` and member initializer list; `id()`, `isbn()`, `title()`, and `is_available()` are `const`.
2. `checkout()` returns `true` only when currently available, marking it unavailable.
3. `return_book()` returns `true` only when currently checked out, marking it available.
4. `LibraryCatalog` supports `add_book`, `checkout_isbn`, `return_isbn`, and `available_count() const`.
5. Prevent duplicate ISBN insertion in `add_book` (return `false` if ISBN already exists).

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Encapsulation and Book invariants | 25 |
| Static ID and initializer lists | 20 |
| Catalog lookup and duplicate prevention | 25 |
| Checkout/return state transitions | 15 |
| Zero warnings and clean formatting | 15 |

### Hints

- Add a private helper `Book* find_mut(std::string_view isbn)` inside `LibraryCatalog` to avoid duplicating the search loop.
- Remember to mark `explicit` on single-arg constructors where appropriate.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Library tracker reference solution

```cpp
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

class Book {
public:
    Book(std::string isbn, std::string title)
        : id_(++next_id_), isbn_(std::move(isbn)), title_(std::move(title)) {}

    int id() const { return id_; }
    const std::string& isbn() const { return isbn_; }
    const std::string& title() const { return title_; }
    bool is_available() const { return available_; }

    bool checkout() {
        if (!available_) return false;
        available_ = false;
        return true;
    }

    bool return_book() {
        if (available_) return false;
        available_ = true;
        return true;
    }

private:
    inline static int next_id_ = 0;
    int id_;
    std::string isbn_;
    std::string title_;
    bool available_ = true;
};

class LibraryCatalog {
public:
    bool add_book(std::string isbn, std::string title) {
        if (find_mut(isbn) != nullptr) return false;
        books_.emplace_back(std::move(isbn), std::move(title));
        return true;
    }

    bool checkout_isbn(std::string_view isbn) {
        Book* b = find_mut(isbn);
        return b != nullptr && b->checkout();
    }

    bool return_isbn(std::string_view isbn) {
        Book* b = find_mut(isbn);
        return b != nullptr && b->return_book();
    }

    std::size_t available_count() const {
        std::size_t n = 0;
        for (const Book& b : books_) {
            if (b.is_available()) ++n;
        }
        return n;
    }

    void print_report() const {
        for (const Book& b : books_) {
            std::cout << "#" << b.id() << " [" << b.isbn() << "] " << b.title()
                      << " -> " << (b.is_available() ? "available" : "checked out") << '\n';
        }
        std::cout << "Available: " << available_count() << '/' << books_.size() << '\n';
    }

private:
    Book* find_mut(std::string_view isbn) {
        for (Book& b : books_) {
            if (b.isbn() == isbn) return &b;
        }
        return nullptr;
    }

    std::vector<Book> books_;
};

int main() {
    LibraryCatalog lib;
    std::cout << std::boolalpha;
    std::cout << "add 1: " << lib.add_book("978-01", "Effective Modern C++") << '\n';
    std::cout << "add 2: " << lib.add_book("978-02", "C++ Concurrency in Action") << '\n';
    std::cout << "dup 1: " << lib.add_book("978-01", "Duplicate") << '\n';

    std::cout << "checkout 978-01: " << lib.checkout_isbn("978-01") << '\n';
    std::cout << "checkout 978-01 again: " << lib.checkout_isbn("978-01") << '\n';
    lib.print_report();

    std::cout << "return 978-01: " << lib.return_isbn("978-01") << '\n';
    lib.print_report();
}
```

Expected output:

```text
add 1: true
add 2: true
dup 1: false
checkout 978-01: true
checkout 978-01 again: false
#1 [978-01] Effective Modern C++ -> checked out
#2 [978-02] C++ Concurrency in Action -> available
Available: 1/2
return 978-01: true
#1 [978-01] Effective Modern C++ -> available
#2 [978-02] C++ Concurrency in Action -> available
Available: 2/2
```

Exercises duplicate rejection, double-checkout guard, return transition, and inventory reporting.

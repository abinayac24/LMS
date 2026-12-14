from h import L, C, Q, A, M
from links import links

classes = L("Classes, Encapsulation and Invariants", 50, r"""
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
""", code=[
    C("Encapsulated BankAccount with invariants", r"""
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
""", r"""
withdraw 900 ok? false
withdraw 120 ok? true
Meera: 630.00
""", "Because `owner_` and `balance_` are `private`, external code cannot put `acct` into a negative balance. `print_summary` takes `const BankAccount&` and calls `const` member functions."),
], links=links("classes", "access"))

ctors = L("Constructors, Destructors and Static Members", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- write overloaded constructors, delegating constructors, and member initializer lists,
- explain why member initializer lists are faster and sometimes mandatory (`const` or reference members),
- use `= default` and `= delete` to control compiler-generated special functions,
- use `static` data members and `static` member functions shared across all instances, and trace destructor execution order.

## Member initializer lists

Write `: x_(x), y_(y)` after the constructor parameter list rather than assigning inside `{ x_ = x; }`. Member initializer lists construct fields directly in one step instead of default-initializing and then overwriting them. Fields are always initialized in the **order they are declared in the class**, regardless of the order in the initializer list — keep both orders identical to avoid `-Wreorder` warnings.

## Destructors and scope lifetime

A destructor (`~ClassName()`) takes no parameters and runs automatically in reverse construction order when an object leaves scope (or is `delete`d). This deterministic cleanup is the foundation of RAII (Module 14).

## Static members

A `static` member belongs to the class itself rather than any single instance. With C++17 `inline static`, you can initialize a static counter right inside the class body without a separate `.cpp` definition.

## Real-world application and common mistakes

Configuration registries, connection pools, and object ID generators use `inline static` counters to assign unique IDs safely across instances without external global variables. Resource-owning classes rely on deterministic destructor execution order so locks, files, and timers clean up automatically when scopes exit. Avoid `MyObj x();` with empty parentheses — C++ parses that as a function declaration ("most vexing parse"); write `MyObj x;` or `MyObj x{};` instead, and always list fields in your member initializer list in the exact order they are declared inside the class body.
""", code=[
    C("Initializer lists, delegating constructors, destructors and static ID", r"""
#include <iostream>
#include <string>

class Task {
public:
    Task(std::string title, int priority)
        : id_(++next_id_), title_(std::move(title)), priority_(priority) {
        std::cout << "[create #" << id_ << "] " << title_ << '\n';
    }

    explicit Task(std::string title) : Task(std::move(title), 1) {}

    ~Task() {
        std::cout << "[destroy #" << id_ << "] " << title_ << '\n';
    }

    static int total_created() { return next_id_; }
    int id() const { return id_; }
    int priority() const { return priority_; }

private:
    inline static int next_id_ = 0;
    int id_;
    std::string title_;
    int priority_;
};

int main() {
    Task t1("Write tests", 3);
    {
        Task t2("Update docs");
        std::cout << "t2 priority=" << t2.priority() << '\n';
    }
    std::cout << "Total created so far: " << Task::total_created() << '\n';
}
""", r"""
[create #1] Write tests
[create #2] Update docs
t2 priority=1
[destroy #2] Update docs
Total created so far: 2
[destroy #1] Write tests
""", "`t2` delegates to the two-argument constructor and is destroyed at the end of the inner `{}` block before `t1` is destroyed at the end of `main`."),
], links=links("constructor", "destructor"))

practice = L("Practice: Class Design Exercises", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- design small value-like and invariant-enforcing classes with clean constructors,
- mark mutators vs `const` observers accurately,
- spot initializer-order, missing-`const`, and most-vexing-parse bugs.

## Beginner

**B1. Rectangle class.** Create `Rectangle(double w, double h)` clamping negative values to `0`, with `area()`, `perimeter()`, and `scale(double factor)`.

**B2. Counter with step.** Create `Counter(int start = 0, int step = 1)` with `increment()`, `reset()`, and `value() const`.

## Intermediate

**I1. Rational number.** Create `Rational(int num, int den)` that refuses `den == 0` (falls back to `1`) and automatically reduces the fraction using `std::gcd` in the constructor.

**I2. Stopwatch / Lap tracker.** Create a `LapTracker` storing lap times in a `std::vector<double>`, exposing `add_lap(double)`, `best_lap() const`, and `count() const`.

## Advanced

**A1. Bounded RingBuffer.** Implement a fixed-capacity integer circular buffer (`capacity` 4) supporting `push(int)` (overwriting oldest when full) and `sum() const`.

## Debugging exercise

```cpp
class Box {
    int width_;
public:
    Box() : width_(10) {}
    int width() { return width_; } // BUG: missing const
};

void show(const Box& b) {
    std::cout << b.width() << '\n'; // Compile error!
}
```

**What is wrong?** `show` receives `const Box&`, so it can only call `const`-qualified member functions. Add `const` after `int width()`.

## Real-world scenario: shopping cart item

E-commerce backends model `CartLine` with SKU, unit price in integer cents (never floating-point currency!), and quantity >= 1, guaranteeing line subtotals never suffer binary rounding drift. Adding a `line_total_cents() const` observer lets reporting modules sum carts through `const CartLine&` without copying strings.

## Self-check challenge

Add an `is_full() const` method and a `clear()` method to `RingBuffer4`, then write three assertions testing empty state, wrap-around overwrite, and reset behavior.
""", code=[
    C("B1/I1 solutions: Rectangle and reduced Rational", r"""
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
""", r"""
area=48 perim=28
-3/4
""", "`std::gcd` (from `<numeric>`) normalizes `18 / -24` to `-3/4` at construction time so the invariant always holds."),
    C("A1 solution: fixed-capacity RingBuffer", r"""
#include <array>
#include <iostream>

class RingBuffer4 {
public:
    void push(int v) {
        data_[head_] = v;
        head_ = (head_ + 1) % 4;
        if (count_ < 4) ++count_;
    }
    int sum() const {
        int s = 0;
        for (std::size_t i = 0; i < count_; ++i) s += data_[i];
        return s;
    }
    std::size_t size() const { return count_; }
private:
    std::array<int, 4> data_{};
    std::size_t head_ = 0;
    std::size_t count_ = 0;
};

int main() {
    RingBuffer4 rb;
    for (int x : {10, 20, 30, 40, 50}) rb.push(x);
    std::cout << "size=" << rb.size() << " sum=" << rb.sum() << '\n';
}
""", r"""
size=4 sum=140
""", "After pushing 5 values into capacity 4, `50` overwrites `10`, leaving `{50, 20, 30, 40}` whose sum is `140`."),
])

quiz = L("Quiz: Classes and Encapsulation", 20, r"""
## Learning objectives

- Test your understanding of access specifiers, `const` methods, member initializer lists, constructors, and destructors.
""", quiz=[
    Q("mcq", "What is the only language difference between `struct` and `class` in C++?", 1,
      "`struct` defaults to `public` members and inheritance; `class` defaults to `private`.",
      options=["struct cannot have member functions", "Default access is public in struct and private in class", "struct lives on the stack and class on the heap", "class cannot have constructors"]),
    Q("mcq", "Why should constructors prefer member initializer lists over assignments inside the constructor body?", 2,
      "Initializer lists construct members directly without default-initializing first, and are required for `const` and reference members.",
      options=["They bypass access specifiers", "They prevent destructors from running", "They avoid redundant default-initialization and support const/reference fields", "They allow skipping the class semicolon"]),
    Q("truefalse", "Marking a member function `const` lets it be called on a `const` object or `const&` parameter.", True,
      "Only `const`-qualified member functions may be invoked through a `const` object or reference."),
    Q("output", "In what order are `a` and `b` destroyed at the end of `{}`?", 1,
      "Local automatic objects are destroyed in reverse order of construction: `b` first, then `a`.",
      code=r"""
{
    Task a("First");
    Task b("Second");
}
""", options=["a then b", "b then a", "Depends on compiler", "Only a is destroyed"]),
    Q("short", "What keyword marks a single-argument constructor so it will not be called implicitly for type conversions?",
      "explicit",
      "Adding `explicit` prevents unintended implicit conversions like `func(\"hello\")` silently constructing a temporary object."),
    Q("mcq", "In what order are data members initialized by a constructor's member initializer list?", 1,
      "C++ always initializes members in the exact order they are declared inside the class body, regardless of initializer-list order.",
      options=["Alphabetical order by member name", "The order members are declared in the class", "The order written after the colon :", "Reverse order of declaration"]),
    Q("fill", "Which C++17 syntax lets you define and initialize a class-wide static counter directly inside the class definition?", "inline static",
      "`inline static int next_id_ = 0;` avoids needing a separate out-of-class definition in a `.cpp` file."),
])

assignment = L("Assignment: Library Book & Loan Tracker", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- model two cooperating classes (`Book` and `LibraryCatalog`) with private state and invariants,
- use `inline static` ID generation and `const` observer methods,
- implement checkout, return, and availability reporting without leaking internal mutable references.

## Design and edge-case notes

Keep `Book`'s title, ISBN, and availability encapsulated. `checkout()` should fail (`return false`) if the book is already checked out, and `return_book()` should fail if the book was not checked out. `LibraryCatalog` stores a `std::vector<Book>`, assigns unique sequential IDs via an `inline static` counter, and searches by ISBN cleanly.
""", assignment=A(
    "Library Book & Loan Tracker",
    r"""
Implement `Book` (ID, ISBN, title, available flag) and `LibraryCatalog` (add book, checkout by ISBN, return by ISBN, print inventory summary) and drive a multi-step checkout/return scenario in `main`.
""",
    [
        "`Book` uses an `inline static int next_id_` and member initializer list; `id()`, `isbn()`, `title()`, and `is_available()` are `const`.",
        "`checkout()` returns `true` only when currently available, marking it unavailable.",
        "`return_book()` returns `true` only when currently checked out, marking it available.",
        "`LibraryCatalog` supports `add_book`, `checkout_isbn`, `return_isbn`, and `available_count() const`.",
        "Prevent duplicate ISBN insertion in `add_book` (return `false` if ISBN already exists).",
    ],
    [("Encapsulation and Book invariants", 25), ("Static ID and initializer lists", 20),
     ("Catalog lookup and duplicate prevention", 25), ("Checkout/return state transitions", 15),
     ("Zero warnings and clean formatting", 15)],
    ["Add a private helper `Book* find_mut(std::string_view isbn)` inside `LibraryCatalog` to avoid duplicating the search loop.",
     "Remember to mark `explicit` on single-arg constructors where appropriate."],
    C("Library tracker reference solution", r"""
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
""", r"""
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
""", "Exercises duplicate rejection, double-checkout guard, return transition, and inventory reporting."),
))

MODULE = M("Object-Oriented Programming: Classes and Encapsulation",
           "Classes vs structs, access control, invariants, const methods, constructors, destructors and static members.",
           [classes, ctors], [practice], [quiz, assignment])

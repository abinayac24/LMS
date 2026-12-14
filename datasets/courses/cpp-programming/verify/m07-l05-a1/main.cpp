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

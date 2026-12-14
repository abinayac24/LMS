## Learning objectives

By the end of this lesson you will be able to:

- throw and catch standard and custom exceptions derived from `std::exception`,
- catch exceptions by `const&` in most-specific-to-most-general order,
- explain `noexcept`, stack unwinding, and exception-safety guarantees (basic, strong, nothrow),
- decide when to use exceptions vs return values (`std::optional` / error codes) vs assertions.

## Standard exception handling

Use exceptions for **exceptional runtime failures** that a function cannot handle locally (missing files, invalid parsed configuration, violated API preconditions). Always throw by value (`throw std::invalid_argument("...");`) and catch by **`const&`** (`catch (const std::exception& e)`) so you avoid object slicing and unnecessary copies.

```
std::exception
 ├── std::logic_error       (invalid_argument, out_of_range, length_error)
 └── std::runtime_error     (overflow_error, underflow_error, system_error)
```

## Stack unwinding and noexcept

When an exception is thrown, C++ destroys all local stack objects in reverse order as it unwinds the call stack back to the matching `catch` block. Because destructors run during unwinding, **never let a destructor throw an exception** (destructors are implicitly `noexcept`!). Mark functions that cannot fail (like swap, move constructors, simple getters) as `noexcept` so the compiler and containers like `std::vector` can optimize moves safely.

## Real-world application and common mistakes

Server request handlers, database drivers, and parsers throw typed exceptions at low levels and convert them into structured error responses at a top-level boundary.

- Catching by value (`catch (std::exception e)`), which slices derived messages off!
- Using `catch (...)` everywhere to silently swallow errors without logging or recovering.
- Using exceptions for ordinary control flow (like ending a loop).
- Letting an exception escape a destructor during stack unwinding, which immediately terminates the process (`std::terminate`).
- Returning raw error codes silently where callers easily ignore them instead of either throwing or marking return values `[[nodiscard]]`.

#### Example: Custom exception class and stack unwinding

```cpp
#include <iostream>
#include <stdexcept>
#include <string>

class ValidationError : public std::runtime_error {
public:
    ValidationError(int line, const std::string& msg)
        : std::runtime_error("line " + std::to_string(line) + ": " + msg), line_(line) {}
    int line() const noexcept { return line_; }
private:
    int line_;
};

struct ScopeTrace {
    std::string name;
    explicit ScopeTrace(std::string n) : name(std::move(n)) {
        std::cout << "enter " << name << '\n';
    }
    ~ScopeTrace() { std::cout << "exit " << name << '\n'; }
};

int parse_port(const std::string& s, int line) {
    ScopeTrace trace("parse_port");
    std::size_t pos = 0;
    int port = std::stoi(s, &pos);
    if (pos != s.size()) throw ValidationError(line, "trailing characters");
    if (port < 1 || port > 65535) throw ValidationError(line, "port out of range 1..65535");
    return port;
}

int main() {
    for (const char* raw : {"8080", "99999", "80abc"}) {
        try {
            int p = parse_port(raw, 12);
            std::cout << "valid port: " << p << '\n';
        } catch (const ValidationError& e) {
            std::cout << "ValidationError (line " << e.line() << "): " << e.what() << '\n';
        } catch (const std::exception& e) {
            std::cout << "Error: " << e.what() << '\n';
        }
    }
}
```

Expected output:

```text
enter parse_port
exit parse_port
valid port: 8080
enter parse_port
exit parse_port
ValidationError (line 12): line 12: port out of range 1..65535
enter parse_port
exit parse_port
ValidationError (line 12): line 12: trailing characters
```

When `parse_port` throws `ValidationError`, `ScopeTrace`'s destructor still runs during stack unwinding, preventing resource leaks.

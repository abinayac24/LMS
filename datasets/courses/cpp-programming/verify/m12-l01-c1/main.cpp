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

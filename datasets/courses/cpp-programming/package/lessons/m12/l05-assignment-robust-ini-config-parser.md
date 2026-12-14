## Learning objectives

By the end of this assignment you will be able to:

- build a line-by-line parser that reports rich contextual errors via a custom `ConfigParseError`,
- use `noexcept` observer methods and catch-by-`const&` cleanly,
- recover per-line or fail atomically while preserving valid existing configuration state.

## Design and edge-case notes

An INI-style config line has `key=value` (ignoring blank lines and `#` comments). Reject lines without `=`, empty keys, duplicate keys, or invalid integer port/timeout values by throwing a `ConfigParseError` carrying the 1-based line number. Provide a strong-guarantee `load_config(std::map<std::string, std::string>& cfg, ...)` helper so failed reloads never leave a partially overwritten map.

## Assignment: Robust INI Config Parser

Implement `ConfigParseError` (inheriting `std::runtime_error` with `int line() const noexcept`) and `parse_config` parsing multi-line `key=value` text with `#` comments, rejecting syntax/duplicate errors, and testing both a valid config and two malformed configs.

### Requirements

1. Define `ConfigParseError` storing the 1-based line number and exposing `int line() const noexcept`.
2. Skip blank lines and lines starting with `#` (after trimming whitespace).
3. Throw `ConfigParseError` if a non-comment line lacks `=`, has an empty key, or repeats an existing key.
4. Implement `reload_config(std::map<std::string, std::string>& target, std::string_view text)` with the strong exception guarantee (prepare new map, then `target.swap(fresh)`).
5. Include a `get_int(const std::map<std::string, std::string>&, std::string_view key, int min_v, int max_v)` helper that throws `std::out_of_range` or `std::invalid_argument` on missing/invalid numbers.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Custom exception with noexcept accessor | 20 |
| Parsing comments, blanks, and errors | 30 |
| Strong exception guarantee on reload | 20 |
| Validated integer getter | 15 |
| Zero warnings and clean test output | 15 |

### Hints

- Use `std::istringstream` with `std::getline` to iterate lines while incrementing a `line_no` counter.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: INI config parser reference solution

```cpp
#include <cctype>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>

class ConfigParseError : public std::runtime_error {
public:
    ConfigParseError(int line, const std::string& msg)
        : std::runtime_error("line " + std::to_string(line) + ": " + msg), line_(line) {}
    int line() const noexcept { return line_; }
private:
    int line_;
};

std::string trim(std::string_view s) {
    std::size_t a = 0;
    while (a < s.size() && std::isspace(static_cast<unsigned char>(s[a]))) ++a;
    std::size_t b = s.size();
    while (b > a && std::isspace(static_cast<unsigned char>(s[b - 1]))) --b;
    return std::string(s.substr(a, b - a));
}

void reload_config(std::map<std::string, std::string>& target, const std::string& text) {
    std::map<std::string, std::string> fresh;
    std::istringstream iss(text);
    std::string raw;
    int line_no = 0;
    while (std::getline(iss, raw)) {
        ++line_no;
        std::string line = trim(raw);
        if (line.empty() || line[0] == '#') continue;
        auto eq = line.find('=');
        if (eq == std::string::npos) throw ConfigParseError(line_no, "missing '='");
        std::string key = trim(std::string_view(line).substr(0, eq));
        std::string val = trim(std::string_view(line).substr(eq + 1));
        if (key.empty()) throw ConfigParseError(line_no, "empty key");
        if (!fresh.emplace(std::move(key), std::move(val)).second) {
            throw ConfigParseError(line_no, "duplicate key");
        }
    }
    target.swap(fresh);
}

int get_int(const std::map<std::string, std::string>& cfg, const std::string& key, int lo, int hi) {
    auto it = cfg.find(key);
    if (it == cfg.end()) throw std::out_of_range("missing key: " + key);
    std::size_t pos = 0;
    int v = std::stoi(it->second, &pos);
    if (pos != it->second.size() || v < lo || v > hi) {
        throw std::invalid_argument("invalid int for " + key);
    }
    return v;
}

int main() {
    std::map<std::string, std::string> cfg;
    const std::string good = "# Server config\nhost = 127.0.0.1\nport = 8080\n";
    reload_config(cfg, good);
    std::cout << "Loaded host=" << cfg["host"] << " port=" << get_int(cfg, "port", 1, 65535) << '\n';

    const std::string bad_syntax = "host = localhost\nbad_line_without_equals\n";
    try {
        reload_config(cfg, bad_syntax);
    } catch (const ConfigParseError& e) {
        std::cout << "Caught parse error at line " << e.line() << ": " << e.what() << '\n';
    }
    std::cout << "Existing config preserved? host=" << cfg["host"] << '\n';

    const std::string bad_dup = "port = 80\nport = 443\n";
    try {
        reload_config(cfg, bad_dup);
    } catch (const ConfigParseError& e) {
        std::cout << "Caught duplicate at line " << e.line() << ": " << e.what() << '\n';
    }
}
```

Expected output:

```text
Loaded host=127.0.0.1 port=8080
Caught parse error at line 2: line 2: missing '='
Existing config preserved? host=127.0.0.1
Caught duplicate at line 2: line 2: duplicate key
```

Validates INI parsing, catches syntax and duplicate-key errors with exact line numbers, and keeps `cfg` intact when reload fails.

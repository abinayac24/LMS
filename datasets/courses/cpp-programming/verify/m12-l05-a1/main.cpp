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

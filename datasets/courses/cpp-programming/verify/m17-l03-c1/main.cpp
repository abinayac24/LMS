#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <string_view>

namespace net::http {
std::map<std::string, std::string> parse_query(std::string_view qs) {
    std::map<std::string, std::string> params;
    std::istringstream iss{std::string(qs)};
    std::string pair;
    while (std::getline(iss, pair, '&')) {
        if (pair.empty()) continue;
        auto eq = pair.find('=');
        if (eq == std::string::npos) params[pair] = "";
        else params[pair.substr(0, eq)] = pair.substr(eq + 1);
    }
    return params;
}
} // namespace net::http

int main() {
    int passed = 0, failed = 0;
    auto check = [&](bool cond, const char* name) {
        if (cond) ++passed;
        else { ++failed; std::cout << "FAIL: " << name << '\n'; }
    };

    auto q1 = net::http::parse_query("page=2&sort=asc&tag=cpp");
    check(q1.size() == 3, "size is 3");
    check(q1["page"] == "2", "page == 2");
    check(q1["sort"] == "asc", "sort == asc");

    auto q2 = net::http::parse_query("flagonly&&k=v");
    check(q2.size() == 2 && q2["flagonly"] == "" && q2["k"] == "v", "empty segment & bare flag");

    std::cout << "Passed: " << passed << ", Failed: " << failed << '\n';
    return failed == 0 ? 0 : 1;
}

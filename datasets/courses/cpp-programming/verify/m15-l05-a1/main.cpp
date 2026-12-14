#include <algorithm>
#include <future>
#include <iostream>
#include <map>
#include <optional>
#include <ranges>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

enum class Level { Info, Warn, Error };

struct LogEntry {
    Level level;
    int code;
};

struct WorkerStats {
    int info = 0;
    int warn = 0;
    int error = 0;
    int malformed = 0;
    std::vector<int> error_codes;
};

std::optional<LogEntry> parse_log(std::string_view line) {
    std::istringstream iss{std::string(line)};
    std::string tag;
    int code = 0;
    if (!(iss >> tag >> code)) return std::nullopt;
    if (tag == "[INFO]") return LogEntry{Level::Info, code};
    if (tag == "[WARN]") return LogEntry{Level::Warn, code};
    if (tag == "[ERROR]") return LogEntry{Level::Error, code};
    return std::nullopt;
}

WorkerStats process_slice(const std::vector<std::string>& logs, std::size_t beg, std::size_t end) {
    WorkerStats st;
    for (std::size_t i = beg; i < end; ++i) {
        auto parsed = parse_log(logs[i]);
        if (!parsed) {
            ++st.malformed;
            continue;
        }
        switch (parsed->level) {
            case Level::Info: ++st.info; break;
            case Level::Warn: ++st.warn; break;
            case Level::Error:
                ++st.error;
                st.error_codes.push_back(parsed->code);
                break;
        }
    }
    return st;
}

int main() {
    std::vector<std::string> logs{
        "[INFO] 200 ok",
        "[WARN] 429 rate_limit",
        "[ERROR] 503 db_down",
        "corrupted_line",
        "[ERROR] 404 not_found",
        "[INFO] 201 created",
        "[ERROR] 500 panic",
        "[ERROR] 503 timeout",
    };

    std::size_t mid = logs.size() / 2;
    auto f1 = std::async(std::launch::async, process_slice, std::cref(logs), 0, mid);
    auto f2 = std::async(std::launch::async, process_slice, std::cref(logs), mid, logs.size());

    WorkerStats s1 = f1.get();
    WorkerStats s2 = f2.get();

    int total_err = s1.error + s2.error;
    std::vector<int> all_codes = std::move(s1.error_codes);
    all_codes.insert(all_codes.end(), s2.error_codes.begin(), s2.error_codes.end());
    std::sort(all_codes.begin(), all_codes.end());
    all_codes.erase(std::unique(all_codes.begin(), all_codes.end()), all_codes.end());

    std::cout << "Info=" << (s1.info + s2.info)
              << " Warn=" << (s1.warn + s2.warn)
              << " Error=" << total_err
              << " Malformed=" << (s1.malformed + s2.malformed) << '\n';

    std::cout << "Critical 5xx codes:";
    for (int c : all_codes | std::views::filter([](int x) { return x >= 500; })) {
        std::cout << ' ' << c;
    }
    std::cout << '\n';
}

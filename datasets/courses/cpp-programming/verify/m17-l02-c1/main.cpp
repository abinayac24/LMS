#include <cassert>
#include <iostream>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

struct CliOptions {
    bool verbose = false;
    int limit = 10;
    std::string input_file;
};

std::optional<CliOptions> parse_args(const std::vector<std::string_view>& args, std::string& err) {
    CliOptions opt;
    for (std::size_t i = 1; i < args.size(); ++i) {
        if (args[i] == "--verbose" || args[i] == "-v") {
            opt.verbose = true;
        } else if (args[i] == "--limit" && i + 1 < args.size()) {
            opt.limit = std::stoi(std::string(args[++i]));
        } else if (!args[i].empty() && args[i][0] == '-') {
            err = "unknown option: " + std::string(args[i]);
            return std::nullopt;
        } else {
            opt.input_file = std::string(args[i]);
        }
    }
    if (opt.input_file.empty()) {
        err = "missing input file";
        return std::nullopt;
    }
    return opt;
}

int main(int argc, char* argv[]) {
    std::vector<std::string_view> args(argv, argv + argc);
    std::string err;
    auto opt = parse_args(args, err);
    if (!opt) {
        std::cerr << "Error: " << err << '\n';
        return 2;
    }
    std::cout << "file=" << opt->input_file << " limit=" << opt->limit
              << " verbose=" << std::boolalpha << opt->verbose << '\n';
}

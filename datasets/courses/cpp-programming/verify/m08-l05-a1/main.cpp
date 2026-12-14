#include <cctype>
#include <iostream>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

class TextFilter {
public:
    virtual ~TextFilter() = default;
    virtual std::string apply(std::string_view input) const = 0;
};

class TrimFilter final : public TextFilter {
public:
    std::string apply(std::string_view input) const override {
        std::size_t first = 0;
        while (first < input.size() && std::isspace(static_cast<unsigned char>(input[first]))) ++first;
        std::size_t last = input.size();
        while (last > first && std::isspace(static_cast<unsigned char>(input[last - 1]))) --last;
        return std::string(input.substr(first, last - first));
    }
};

class ReplaceCharFilter final : public TextFilter {
public:
    ReplaceCharFilter(char from, char to) : from_(from), to_(to) {}
    std::string apply(std::string_view input) const override {
        std::string out(input);
        for (char& ch : out) {
            if (ch == from_) ch = to_;
        }
        return out;
    }
private:
    char from_, to_;
};

class UpperFilter final : public TextFilter {
public:
    std::string apply(std::string_view input) const override {
        std::string out(input);
        for (char& ch : out) {
            ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
        }
        return out;
    }
};

class PrefixFilter final : public TextFilter {
public:
    explicit PrefixFilter(std::string prefix) : prefix_(std::move(prefix)) {}
    std::string apply(std::string_view input) const override {
        return input.empty() ? std::string{} : prefix_ + std::string(input);
    }
private:
    std::string prefix_;
};

class Pipeline {
public:
    void add(std::unique_ptr<TextFilter> filter) {
        filters_.push_back(std::move(filter));
    }
    std::string run(std::string text) const {
        for (const auto& f : filters_) {
            text = f->apply(text);
        }
        return text;
    }
private:
    std::vector<std::unique_ptr<TextFilter>> filters_;
};

int main() {
    Pipeline p;
    p.add(std::make_unique<TrimFilter>());
    p.add(std::make_unique<ReplaceCharFilter>(' ', '_'));
    p.add(std::make_unique<UpperFilter>());
    p.add(std::make_unique<PrefixFilter>("TAG:"));

    for (const char* sample : {"  hello world  ", "   ", " cpp 20 rocks "}) {
        std::cout << '[' << p.run(sample) << "]\n";
    }
}

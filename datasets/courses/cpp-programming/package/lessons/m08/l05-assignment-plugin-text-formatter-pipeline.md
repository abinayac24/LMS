## Learning objectives

By the end of this assignment you will be able to:

- design an abstract `TextFilter` interface with multiple interchangeable concrete implementations,
- compose a `Pipeline` class that owns filters via `std::unique_ptr<TextFilter>`,
- apply polymorphism to process multi-line text inputs without `switch` or type tags.

## Design and edge-case notes

Avoid adding a `type` enum or `dynamic_cast` inside `Pipeline` — let virtual dispatch do the work. Handle empty strings safely in every filter (`TrimFilter`, `CollapseSpacesFilter`, `PrefixFilter`, and `UpperFilter`), and test chaining them in sequence on sample input lines.

## Assignment: Plugin Text Formatter Pipeline

Build a `TextFilter` interface (`virtual std::string apply(std::string_view) const = 0;`) with four concrete filters (`TrimFilter`, `UpperFilter`, `PrefixFilter`, `ReplaceCharFilter`) and a `Pipeline` class that runs a sequence of filters on input strings.

### Requirements

1. Define abstract `TextFilter` with `virtual ~TextFilter() = default;` and pure virtual `apply`.
2. Implement `TrimFilter` (strips leading/trailing whitespace), `UpperFilter`, `PrefixFilter(prefix)`, and `ReplaceCharFilter(from, to)`.
3. Implement `Pipeline` storing `std::vector<std::unique_ptr<TextFilter>>` with `add(std::unique_ptr<TextFilter>)` and `run(std::string) const`.
4. Use `override` on every overridden method and `final` on concrete filter classes.
5. Run the pipeline on three sample inputs including an empty/whitespace-only string.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Abstract interface and virtual destructor | 20 |
| Four correct concrete filters | 35 |
| Pipeline ownership and composition | 25 |
| Edge-case handling (empty strings) | 10 |
| Zero compiler warnings | 10 |

### Hints

- In `TrimFilter`, find the first and last non-whitespace characters using `std::isspace(static_cast<unsigned char>(ch))`.
- If all characters are whitespace, return an empty `std::string` immediately.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Text filter pipeline reference solution

```cpp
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
```

Expected output:

```text
[TAG:HELLO_WORLD]
[]
[TAG:CPP_20_ROCKS]
```

Chains four polymorphic filters without conditional branches; an all-whitespace input trims to empty and stays empty.

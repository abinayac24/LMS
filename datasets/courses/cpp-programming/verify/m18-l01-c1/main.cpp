#include <algorithm>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

class Service {
public:
    virtual ~Service() = default;
    virtual std::string_view name() const noexcept = 0;
};

class CacheService final : public Service {
public:
    std::string_view name() const noexcept override { return "CacheService"; }
};

std::optional<int> find_index(const std::vector<int>& v, int target) {
    auto it = std::find(v.begin(), v.end(), target);
    if (it == v.end()) return std::nullopt;
    return static_cast<int>(it - v.begin());
}

int main() {
    std::unique_ptr<Service> svc = std::make_unique<CacheService>();
    std::cout << "Running: " << svc->name() << '\n';

    std::vector<int> ids{101, 205, 309, 412};
    if (auto idx = find_index(ids, 309)) {
        std::cout << "Found 309 at index " << *idx << '\n';
    }
}

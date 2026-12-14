#include <iostream>
#include <memory>
#include <string>
#include <vector>

struct Plugin {
    virtual ~Plugin() = default;
    virtual std::string run() const = 0;
};

struct UpperPlugin final : Plugin {
    std::string run() const override { return "UPPER_OK"; }
};

struct AuditPlugin final : Plugin {
    std::string run() const override { return "AUDIT_OK"; }
};

int main() {
    std::vector<std::unique_ptr<Plugin>> plugins;
    plugins.push_back(std::make_unique<UpperPlugin>());
    plugins.push_back(std::make_unique<AuditPlugin>());

    for (const auto& p : plugins) {
        std::cout << p->run() << '\n';
    }
}

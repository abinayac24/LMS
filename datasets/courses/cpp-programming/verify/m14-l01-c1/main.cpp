#include <iostream>
#include <memory>
#include <string>

struct Resource {
    std::string name;
    explicit Resource(std::string n) : name(std::move(n)) {
        std::cout << "+ acquire " << name << '\n';
    }
    ~Resource() { std::cout << "- release " << name << '\n'; }
};

struct Node {
    std::string label;
    std::shared_ptr<Node> next;
    std::weak_ptr<Node> parent; // weak_ptr avoids cycle leak!
    explicit Node(std::string l) : label(std::move(l)) {}
    ~Node() { std::cout << "~Node " << label << '\n'; }
};

int main() {
    auto u = std::make_unique<Resource>("Config");
    auto u2 = std::move(u);
    std::cout << "u is null after move: " << std::boolalpha << (u == nullptr) << '\n';

    auto root = std::make_shared<Node>("root");
    auto child = std::make_shared<Node>("child");
    root->next = child;
    child->parent = root;

    std::cout << "root use_count: " << root.use_count() << '\n';
    if (auto locked = child->parent.lock()) {
        std::cout << "child parent: " << locked->label << '\n';
    }
}

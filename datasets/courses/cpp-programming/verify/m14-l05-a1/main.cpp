#include <iostream>
#include <memory>
#include <string>
#include <vector>

class DocNode : public std::enable_shared_from_this<DocNode> {
public:
    static std::shared_ptr<DocNode> create(std::string name) {
        return std::shared_ptr<DocNode>(new DocNode(std::move(name)));
    }

    ~DocNode() {
        std::cout << "~DocNode(" << name_ << ")\n";
    }

    std::shared_ptr<DocNode> add_child(std::string name) {
        auto child = create(std::move(name));
        child->parent_ = weak_from_this();
        children_.push_back(child);
        return child;
    }

    std::string full_path() const {
        std::vector<std::string> parts{name_};
        auto cur = parent_.lock();
        while (cur) {
            parts.push_back(cur->name_);
            cur = cur->parent_.lock();
        }
        std::string out;
        for (auto it = parts.rbegin(); it != parts.rend(); ++it) {
            out += '/' + *it;
        }
        return out;
    }

private:
    explicit DocNode(std::string name) : name_(std::move(name)) {}

    std::string name_;
    std::weak_ptr<DocNode> parent_;
    std::vector<std::shared_ptr<DocNode>> children_;
};

int main() {
    auto root = DocNode::create("workspace");
    auto src = root->add_child("src");
    auto leaf = src->add_child("main.cpp");

    std::cout << "Leaf path: " << leaf->full_path() << '\n';
    std::cout << "root use_count: " << root.use_count() << '\n';

    leaf.reset();
    src.reset();
    std::cout << "Resetting root now:\n";
    root.reset();
    std::cout << "Done.\n";
}

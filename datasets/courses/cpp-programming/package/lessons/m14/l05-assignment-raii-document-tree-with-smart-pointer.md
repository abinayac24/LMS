## Learning objectives

By the end of this assignment you will be able to:

- model hierarchical ownership with `std::shared_ptr` (parent-to-children) and `std::weak_ptr` (child-to-parent),
- move large payloads with `std::move` without unnecessary copies,
- verify deterministic destruction order with zero reference-cycle leaks.

## Design and edge-case notes

Build a small tree of `DocNode` objects (`name`, children stored as `std::vector<std::shared_ptr<DocNode>>`, and `parent` stored as `std::weak_ptr<DocNode>`). Because `std::enable_shared_from_this<DocNode>` (or a static factory returning `std::shared_ptr<DocNode>`) lets `add_child` set `child->parent = parent_ptr`, test adding grandchildren, printing each node's path back to the root via `.lock()`, and confirming every destructor runs when the root goes out of scope!

## Assignment: RAII Document Tree with Smart Pointers

Implement `DocNode` using `std::shared_ptr` for children and `std::weak_ptr` for parent back-links, provide `add_child`, `full_path()`, and destruction logging, and prove no memory cycle keeps nodes alive after `root` resets.

### Requirements

1. Inherit `std::enable_shared_from_this<DocNode>` and construct nodes via a static `create(std::string name)` factory.
2. Store children in `std::vector<std::shared_ptr<DocNode>>` and parent in `std::weak_ptr<DocNode>`.
3. Implement `add_child(std::string name)` setting `child->parent_ = weak_from_this()` and returning `std::shared_ptr<DocNode>`.
4. Implement `full_path() const` walking `parent_.lock()` upward to build `/root/sub/leaf`.
5. Log construction and destruction in `main` and explicitly call `root.reset()` to prove all nodes destroy immediately.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Factory + enable_shared_from_this | 25 |
| weak_ptr parent back-link | 25 |
| full_path traversal via lock() | 25 |
| Verified zero cycle leak on reset() | 15 |
| Zero warnings | 10 |

### Hints

- In `full_path()`, walk upward collecting names into a `std::vector<std::string>`, then join them in reverse order.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Document tree reference solution

```cpp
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
```

Expected output:

```text
Leaf path: /workspace/src/main.cpp
root use_count: 1
Resetting root now:
~DocNode(workspace)
~DocNode(src)
~DocNode(main.cpp)
Done.
```

Walks `weak_ptr` parent pointers cleanly to build `/workspace/src/main.cpp`, and releasing `root` destroys all three nodes immediately before `Done.`.

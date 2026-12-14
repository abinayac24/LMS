from h import L, C, Q, A, M
from links import links

raii_smart = L("RAII and Smart Pointers: unique_ptr, shared_ptr and weak_ptr", 55, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain **RAII** (Resource Acquisition Is Initialization) and why it eliminates resource leaks,
- manage exclusive heap ownership with `std::unique_ptr` and `std::make_unique`,
- share ownership with `std::shared_ptr` / `std::make_shared` and break reference cycles with `std::weak_ptr`,
- follow the modern C++ rule: **zero raw owning `new`/`delete` in application code**.

## RAII: tying resource lifetime to object scope

In C++, acquiring a resource (heap memory, file handle, mutex lock, socket) inside a constructor and releasing it inside the destructor guarantees cleanup on every exit path — normal return, early `return`, or thrown exception.

## Smart pointers in `<memory>`

| Pointer | Ownership | Cost | When to use |
|---|---|---|---|
| `std::unique_ptr<T>` | Exclusive (move-only, cannot copy) | Zero overhead over raw `T*` | Default choice for dynamic ownership & polymorphic objects |
| `std::shared_ptr<T>` | Shared (atomic reference count) | Control block + atomic inc/dec | Multiple independent owners with unpredictable last survivor |
| `std::weak_ptr<T>` | Non-owning observer of `shared_ptr` | Requires `.lock()` to access | Caches, parent back-pointers (prevents reference cycles!) |

## Common mistakes

- Passing `std::unique_ptr<T>` by value when a function only needs to *use* the object — pass `T&` or `const T&` (or `T*` if nullable) instead!
- Using `std::shared_ptr` everywhere out of habit; default to `std::unique_ptr` and promote only when shared ownership is genuinely needed.
- Creating a parent/child cycle with `shared_ptr` in both directions (memory never reaches ref-count 0 and leaks forever); make the back-pointer a `weak_ptr`.
""", code=[
    C("unique_ptr, shared_ptr and breaking cycles with weak_ptr", r"""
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
""", r"""
+ acquire Config
u is null after move: true
root use_count: 1
child parent: root
~Node root
~Node child
- release Config
""", "`u` transfers exclusive ownership to `u2` via `std::move`. Because `child->parent` is a `std::weak_ptr`, `root.use_count()` stays `1` and both nodes are cleanly destroyed at the end of `main`."),
], links=links("raii", "unique_ptr", "shared_ptr", "v:smart", "v:raii"))

move_sem = L("Move Semantics and the Rule of Zero / Five", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- distinguish lvalues (named objects with identity) from rvalues (temporary/expiring values),
- explain how `std::move` enables stealing resources instead of deep-copying them,
- apply the **Rule of Zero** (prefer standard members like `std::vector` and `std::unique_ptr`) and **Rule of Five** (for custom resource-owning classes).

## Move semantics in a nutshell

Copying a `std::vector<int>` with a million elements allocates a new buffer and copies every integer. **Moving** simply transfers the internal pointer and size to the destination and leaves the source empty — constant $O(1)$ time!

`std::move(x)` does not actually move bytes by itself: it casts `x` into an rvalue reference (`T&&`), giving the receiver permission to steal `x`'s resources. After `b = std::move(a)`, `a` is in a **valid but unspecified** state (safe to destroy or reassign, do not assume its value).

## The Rule of Zero vs Rule of Five

- **Rule of Zero (95% of classes):** Compose your class out of `std::string`, `std::vector`, and `std::unique_ptr` and write **no** custom destructor, copy constructor, copy assignment, move constructor, or move assignment. The compiler generates the optimal versions automatically!
- **Rule of Five:** If you ever write a custom destructor to manage a raw handle directly, you must explicitly define or `= default` / `= delete` all five special members (copy ctor, copy assign, move ctor, move assign, destructor).

## Real-world application and common mistakes

Moving large buffers, file handles, and `std::unique_ptr` tasks across threads or containers eliminates expensive allocations. Avoid writing `return std::move(local_var);` in a function returning by value — it blocks the compiler's Named Return Value Optimization (NRVO)! Plain `return local_var;` already constructs directly in the caller or moves automatically.
""", code=[
    C("Rule of Five custom Buffer with move tracking", r"""
#include <algorithm>
#include <iostream>
#include <utility>

class OwnedBuffer {
public:
    explicit OwnedBuffer(std::size_t n) : size_(n), data_(n ? new int[n]{} : nullptr) {}
    ~OwnedBuffer() { delete[] data_; }

    OwnedBuffer(const OwnedBuffer& other)
        : size_(other.size_), data_(other.size_ ? new int[other.size_] : nullptr) {
        std::copy(other.data_, other.data_ + size_, data_);
        std::cout << "[copy ctor]\n";
    }
    OwnedBuffer& operator=(const OwnedBuffer& other) {
        if (this != &other) {
            OwnedBuffer tmp(other);
            swap(tmp);
        }
        return *this;
    }

    OwnedBuffer(OwnedBuffer&& other) noexcept
        : size_(std::exchange(other.size_, 0)), data_(std::exchange(other.data_, nullptr)) {
        std::cout << "[move ctor]\n";
    }
    OwnedBuffer& operator=(OwnedBuffer&& other) noexcept {
        if (this != &other) {
            delete[] data_;
            size_ = std::exchange(other.size_, 0);
            data_ = std::exchange(other.data_, nullptr);
        }
        return *this;
    }

    void swap(OwnedBuffer& other) noexcept {
        std::swap(size_, other.size_);
        std::swap(data_, other.data_);
    }
    std::size_t size() const noexcept { return size_; }

private:
    std::size_t size_;
    int* data_;
};

int main() {
    OwnedBuffer a(100);
    OwnedBuffer b = a;              // copy
    OwnedBuffer c = std::move(a);   // move
    std::cout << "a.size=" << a.size() << " b.size=" << b.size() << " c.size=" << c.size() << '\n';
}
""", r"""
[copy ctor]
[move ctor]
a.size=0 b.size=100 c.size=100
""", "`std::exchange(other.data_, nullptr)` transfers the pointer and nulls out the moved-from object in one clean expression. Notice both move operations are `noexcept`."),
], links=links("move_ctor", "move", "rule3", "v:move"))

practice = L("Practice: RAII, Smart Pointers and Moves", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- refactor raw-pointer ownership into `std::unique_ptr` and `std::weak_ptr`,
- write lightweight RAII scope guards for non-memory resources,
- spot copy-vs-move and `shared_ptr` cycle bugs.

## Beginner

**B1. ScopeTimer RAII guard.** Create a small RAII struct that prints `"begin <label>"` on construction and `"end <label>"` on destruction, even when an exception is thrown mid-scope.

## Intermediate

**I1. Factory returning `unique_ptr`.** Write `std::unique_ptr<Connection> open_conn(std::string host)` and transfer it into a `std::vector<std::unique_ptr<Connection>>`.

**I2. Cache with `weak_ptr`.** Store `std::unordered_map<int, std::weak_ptr<Asset>>` so assets are freed automatically when all callers drop their `shared_ptr`s, and reloaded on cache miss.

## Advanced

**A1. Move-only `FileHandle`.** Write a move-only RAII wrapper (`= delete` copy ctor and copy assign; implement `noexcept` move ctor and move assign) managing an integer handle ID.

## Debugging exercise

```cpp
struct Person {
    std::shared_ptr<Person> partner;
};
// alice->partner = bob; bob->partner = alice; // BUG: cycle!
```

**What is wrong?** `alice` and `bob` keep each other's reference count at `1` even after local `shared_ptr`s leave scope, leaking both objects permanently. Change `partner` to `std::weak_ptr<Person>`.

## Real-world scenario: texture & asset cache in game engines

Game engines hold heavyweight textures via `shared_ptr` inside active levels and keep a `weak_ptr` registry so shared assets aren't loaded twice while unused assets unload automatically on level transitions. Move-only RAII wrappers ensure OS file descriptors or network sockets are never accidentally duplicated or closed twice.

## Self-check extension

Add a `count_live()` method to `AssetCache` that removes expired `weak_ptr` entries and returns how many assets are currently loaded in memory.
""", code=[
    C("I2/A1 solutions: weak_ptr cache and move-only resource handle", r"""
#include <iostream>
#include <memory>
#include <string>
#include <unordered_map>
#include <utility>

struct Asset {
    int id;
    explicit Asset(int i) : id(i) { std::cout << "load asset " << id << '\n'; }
    ~Asset() { std::cout << "unload asset " << id << '\n'; }
};

class AssetCache {
public:
    std::shared_ptr<Asset> get(int id) {
        if (auto sp = cache_[id].lock()) return sp;
        auto sp = std::make_shared<Asset>(id);
        cache_[id] = sp;
        return sp;
    }
private:
    std::unordered_map<int, std::weak_ptr<Asset>> cache_;
};

class MoveOnlyHandle {
public:
    explicit MoveOnlyHandle(int fd) : fd_(fd) {}
    ~MoveOnlyHandle() { if (fd_ >= 0) std::cout << "close fd " << fd_ << '\n'; }
    MoveOnlyHandle(const MoveOnlyHandle&) = delete;
    MoveOnlyHandle& operator=(const MoveOnlyHandle&) = delete;
    MoveOnlyHandle(MoveOnlyHandle&& o) noexcept : fd_(std::exchange(o.fd_, -1)) {}
    MoveOnlyHandle& operator=(MoveOnlyHandle&& o) noexcept {
        if (this != &o) {
            if (fd_ >= 0) std::cout << "close fd " << fd_ << '\n';
            fd_ = std::exchange(o.fd_, -1);
        }
        return *this;
    }
    int fd() const noexcept { return fd_; }
private:
    int fd_;
};

int main() {
    AssetCache cache;
    {
        auto a1 = cache.get(7);
        auto a2 = cache.get(7); // cache hit!
        std::cout << "same ptr? " << std::boolalpha << (a1 == a2) << '\n';
    } // asset 7 unloads here
    auto a3 = cache.get(7); // reloaded

    MoveOnlyHandle h1(42);
    MoveOnlyHandle h2 = std::move(h1);
    std::cout << "h1.fd=" << h1.fd() << " h2.fd=" << h2.fd() << '\n';
}
""", r"""
load asset 7
same ptr? true
unload asset 7
load asset 7
h1.fd=-1 h2.fd=42
close fd 42
unload asset 7
""", "`a1` and `a2` share the same `Asset(7)`. Once that inner scope closes, asset 7 unloads; requesting `7` again reloads it cleanly. `MoveOnlyHandle` transfers fd `42` and sets `h1.fd_` to `-1`."),
])

quiz = L("Quiz: RAII, Smart Pointers and Move Semantics", 20, r"""
## Learning objectives

- Check your understanding of RAII, `unique_ptr`, `shared_ptr`, `weak_ptr`, `std::move`, and Rule of Zero/Five.
""", quiz=[
    Q("mcq", "Which smart pointer should be your default choice for owning a single heap-allocated object?", 0,
      "`std::unique_ptr` has zero memory/atomic overhead over a raw pointer and enforces clear single ownership.",
      options=["std::unique_ptr", "std::shared_ptr", "std::weak_ptr", "Raw T*"]),
    Q("mcq", "How do you safely access the object observed by a `std::weak_ptr<T> w`?", 2,
      "`w.lock()` atomically returns a `std::shared_ptr<T>` if the object is still alive, or an empty `shared_ptr` otherwise.",
      options=["*w", "w.get()", "w.lock()", "std::move(w)"]),
    Q("truefalse", "Writing `return std::move(local_vec);` when returning a local variable by value is recommended for performance.", False,
      "`std::move` on a local return value inhibits Named Return Value Optimization (NRVO); just write `return local_vec;`."),
    Q("fill", "What design rule says most classes should compose `std::string`, `std::vector`, and smart pointers so they need no custom destructor or copy/move operators?", "Rule of Zero",
      "Following the Rule of Zero delegates all resource management to tested standard types."),
    Q("short", "Why should move constructors and move assignment operators be marked `noexcept`?",
      "Containers like `std::vector` will only move elements during reallocation if the move constructor is `noexcept` (otherwise they copy to preserve the strong exception guarantee).",
      "`noexcept` unlocks fast vector growth without copies."),
    Q("mcq", "What does `std::exchange(other.ptr_, nullptr)` do inside a move constructor?", 2,
      "`std::exchange` returns the old value of `other.ptr_` while setting `other.ptr_` to `nullptr` in one step.",
      options=["Copies the target object", "Deletes other.ptr_ immediately", "Returns old value of other.ptr_ and replaces it with nullptr", "Swaps two vectors"]),
])

assignment = L("Assignment: RAII Document Tree with Smart Pointers", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- model hierarchical ownership with `std::shared_ptr` (parent-to-children) and `std::weak_ptr` (child-to-parent),
- move large payloads with `std::move` without unnecessary copies,
- verify deterministic destruction order with zero reference-cycle leaks.

## Design and edge-case notes

Build a small tree of `DocNode` objects (`name`, children stored as `std::vector<std::shared_ptr<DocNode>>`, and `parent` stored as `std::weak_ptr<DocNode>`). Because `std::enable_shared_from_this<DocNode>` (or a static factory returning `std::shared_ptr<DocNode>`) lets `add_child` set `child->parent = parent_ptr`, test adding grandchildren, printing each node's path back to the root via `.lock()`, and confirming every destructor runs when the root goes out of scope!
""", assignment=A(
    "RAII Document Tree with Smart Pointers",
    r"""
Implement `DocNode` using `std::shared_ptr` for children and `std::weak_ptr` for parent back-links, provide `add_child`, `full_path()`, and destruction logging, and prove no memory cycle keeps nodes alive after `root` resets.
""",
    [
        "Inherit `std::enable_shared_from_this<DocNode>` and construct nodes via a static `create(std::string name)` factory.",
        "Store children in `std::vector<std::shared_ptr<DocNode>>` and parent in `std::weak_ptr<DocNode>`.",
        "Implement `add_child(std::string name)` setting `child->parent_ = weak_from_this()` and returning `std::shared_ptr<DocNode>`.",
        "Implement `full_path() const` walking `parent_.lock()` upward to build `/root/sub/leaf`.",
        "Log construction and destruction in `main` and explicitly call `root.reset()` to prove all nodes destroy immediately.",
    ],
    [("Factory + enable_shared_from_this", 25), ("weak_ptr parent back-link", 25),
     ("full_path traversal via lock()", 25), ("Verified zero cycle leak on reset()", 15),
     ("Zero warnings", 10)],
    ["In `full_path()`, walk upward collecting names into a `std::vector<std::string>`, then join them in reverse order."],
    C("Document tree reference solution", r"""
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
""", r"""
Leaf path: /workspace/src/main.cpp
root use_count: 1
Resetting root now:
~DocNode(workspace)
~DocNode(src)
~DocNode(main.cpp)
Done.
""", "Walks `weak_ptr` parent pointers cleanly to build `/workspace/src/main.cpp`, and releasing `root` destroys all three nodes immediately before `Done.`."),
))

MODULE = M("RAII, Smart Pointers and Move Semantics",
           "RAII resource safety, unique_ptr, shared_ptr, weak_ptr, lvalues/rvalues, std::move and Rule of Zero/Five.",
           [raii_smart, move_sem], [practice], [quiz, assignment])

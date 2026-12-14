## Learning objectives

By the end of this lesson you will be able to:

- write overloaded constructors, delegating constructors, and member initializer lists,
- explain why member initializer lists are faster and sometimes mandatory (`const` or reference members),
- use `= default` and `= delete` to control compiler-generated special functions,
- use `static` data members and `static` member functions shared across all instances, and trace destructor execution order.

## Member initializer lists

Write `: x_(x), y_(y)` after the constructor parameter list rather than assigning inside `{ x_ = x; }`. Member initializer lists construct fields directly in one step instead of default-initializing and then overwriting them. Fields are always initialized in the **order they are declared in the class**, regardless of the order in the initializer list — keep both orders identical to avoid `-Wreorder` warnings.

## Destructors and scope lifetime

A destructor (`~ClassName()`) takes no parameters and runs automatically in reverse construction order when an object leaves scope (or is `delete`d). This deterministic cleanup is the foundation of RAII (Module 14).

## Static members

A `static` member belongs to the class itself rather than any single instance. With C++17 `inline static`, you can initialize a static counter right inside the class body without a separate `.cpp` definition.

## Real-world application and common mistakes

Configuration registries, connection pools, and object ID generators use `inline static` counters to assign unique IDs safely across instances without external global variables. Resource-owning classes rely on deterministic destructor execution order so locks, files, and timers clean up automatically when scopes exit. Avoid `MyObj x();` with empty parentheses — C++ parses that as a function declaration ("most vexing parse"); write `MyObj x;` or `MyObj x{};` instead, and always list fields in your member initializer list in the exact order they are declared inside the class body.

#### Example: Initializer lists, delegating constructors, destructors and static ID

```cpp
#include <iostream>
#include <string>

class Task {
public:
    Task(std::string title, int priority)
        : id_(++next_id_), title_(std::move(title)), priority_(priority) {
        std::cout << "[create #" << id_ << "] " << title_ << '\n';
    }

    explicit Task(std::string title) : Task(std::move(title), 1) {}

    ~Task() {
        std::cout << "[destroy #" << id_ << "] " << title_ << '\n';
    }

    static int total_created() { return next_id_; }
    int id() const { return id_; }
    int priority() const { return priority_; }

private:
    inline static int next_id_ = 0;
    int id_;
    std::string title_;
    int priority_;
};

int main() {
    Task t1("Write tests", 3);
    {
        Task t2("Update docs");
        std::cout << "t2 priority=" << t2.priority() << '\n';
    }
    std::cout << "Total created so far: " << Task::total_created() << '\n';
}
```

Expected output:

```text
[create #1] Write tests
[create #2] Update docs
t2 priority=1
[destroy #2] Update docs
Total created so far: 2
[destroy #1] Write tests
```

`t2` delegates to the two-argument constructor and is destroyed at the end of the inner `{}` block before `t1` is destroyed at the end of `main`.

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

#### Example: I2/A1 solutions: weak_ptr cache and move-only resource handle

```cpp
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
```

Expected output:

```text
load asset 7
same ptr? true
unload asset 7
load asset 7
h1.fd=-1 h2.fd=42
close fd 42
unload asset 7
```

`a1` and `a2` share the same `Asset(7)`. Once that inner scope closes, asset 7 unloads; requesting `7` again reloads it cleanly. `MoveOnlyHandle` transfers fd `42` and sets `h1.fd_` to `-1`.

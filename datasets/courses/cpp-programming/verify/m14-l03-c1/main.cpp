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

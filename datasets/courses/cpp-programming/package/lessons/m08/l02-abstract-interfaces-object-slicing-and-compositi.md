## Learning objectives

By the end of this lesson you will be able to:

- define pure abstract interfaces (`= 0` methods and virtual destructor, no mutable data),
- diagnose **object slicing** when derived objects are passed or stored by value,
- explain why "prefer composition over inheritance" produces cleaner architectures,
- use `dynamic_cast` safely only when downcasting is genuinely unavoidable.

## Abstract interfaces in C++

C++ has no separate `interface` keyword; instead, an interface is a class with a `virtual ~Interface() = default;` and pure virtual functions (`virtual void send(std::string_view msg) = 0;`). Any class containing at least one pure virtual function is **abstract** and cannot be instantiated directly.

## Beware of object slicing!

If a function takes `Shape s` **by value** instead of `const Shape& s`, passing a `Circle` copies only the `Shape` base part and **slices off** `Circle`'s `radius_` and vtable pointer. Always pass and store polymorphic types by reference (`const Base&`) or pointer (`std::unique_ptr<Base>`).

## Real-world application: composition over inheritance

Plugin architectures (loggers, payment gateways, storage backends) use abstract interfaces to decouple callers from implementations. Meanwhile, when a `Car` "has-an" `Engine`, hold `Engine` as a member field (composition) instead of inheriting `Car : public Engine`. Inheritance models tight coupling ("is-a" substitution), whereas composition keeps interfaces minimal, swap-friendly, and independently testable.

## When dynamic_cast makes sense (and when it does not)

If you find yourself writing chains of `if (auto* e = dynamic_cast<EmailNotifier*>(p))` inside callers, your base interface is missing a virtual operation. Reserve `dynamic_cast` for rare boundary inspections where an optional capability interface is queried safely via `dynamic_cast<Auditable*>(ptr)`. Always prefer adding cohesive virtual methods to the base abstraction so client code remains decoupled from concrete subclasses.

#### Example: Notifier interface and composition in AlertService

```cpp
#include <iostream>
#include <memory>
#include <string>
#include <string_view>
#include <vector>

class Notifier {
public:
    virtual ~Notifier() = default;
    virtual void send(std::string_view msg) const = 0;
};

class EmailNotifier : public Notifier {
public:
    explicit EmailNotifier(std::string addr) : addr_(std::move(addr)) {}
    void send(std::string_view msg) const override {
        std::cout << "[EMAIL -> " << addr_ << "] " << msg << '\n';
    }
private:
    std::string addr_;
};

class SlackNotifier : public Notifier {
public:
    explicit SlackNotifier(std::string channel) : channel_(std::move(channel)) {}
    void send(std::string_view msg) const override {
        std::cout << "[SLACK #" << channel_ << "] " << msg << '\n';
    }
private:
    std::string channel_;
};

class AlertService {
public:
    void add_channel(std::unique_ptr<Notifier> n) {
        channels_.push_back(std::move(n));
    }
    void broadcast(std::string_view msg) const {
        for (const auto& ch : channels_) ch->send(msg);
    }
private:
    std::vector<std::unique_ptr<Notifier>> channels_; // composition
};

int main() {
    AlertService alerts;
    alerts.add_channel(std::make_unique<EmailNotifier>("ops@example.com"));
    alerts.add_channel(std::make_unique<SlackNotifier>("incidents"));
    alerts.broadcast("Disk usage exceeded 90%");
}
```

Expected output:

```text
[EMAIL -> ops@example.com] Disk usage exceeded 90%
[SLACK #incidents] Disk usage exceeded 90%
```

`AlertService` composes a vector of `Notifier` interfaces and broadcasts to any channel implementation without knowing concrete types.

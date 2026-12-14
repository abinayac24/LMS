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

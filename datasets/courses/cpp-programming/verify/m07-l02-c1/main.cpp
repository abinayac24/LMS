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
